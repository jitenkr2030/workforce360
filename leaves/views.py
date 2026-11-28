"""Leave management views."""
import datetime as dt
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, TemplateView, UpdateView

from core.permissions import role_required
from employees.models import Employee
from tenants.models import Organization
from .models import LeaveType, LeaveBalance, LeaveApplication


class LeaveIndexView(LoginRequiredMixin, TemplateView):
    template_name = "leaves/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx

        applications = LeaveApplication.objects.for_tenant(tenant).select_related(
            "employee", "leave_type",
        ).order_by("-applied_at")
        ctx.update({
            "page_title": "Leave Management",
            "pending_applications": applications.filter(status="pending")[:15],
            "recent_applications": applications[:25],
            "leave_types": LeaveType.objects.for_tenant(tenant),
        })
        return ctx


class LeaveApplicationForm(forms.ModelForm):
    class Meta:
        model = LeaveApplication
        fields = ["leave_type", "from_date", "to_date", "duration_unit", "days", "reason", "document"]

    def __init__(self, *args, tenant=None, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.employee = employee
        if tenant:
            self.fields["leave_type"].queryset = LeaveType.objects.for_tenant(tenant)
        self.fields["from_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        self.fields["to_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.tenant = self.tenant
        instance.employee = self.employee
        if commit:
            instance.save()
        return instance


class LeaveCreateView(LoginRequiredMixin, CreateView):
    model = LeaveApplication
    form_class = LeaveApplicationForm
    template_name = "leaves/form.html"
    success_url = reverse_lazy("leaves:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        try:
            kwargs["employee"] = Employee.objects.get(user=self.request.user, tenant=self.request.tenant)
        except Employee.DoesNotExist:
            kwargs["employee"] = None
        return kwargs

    def form_valid(self, form):
        if form.employee is None:
            messages.error(self.request, "Your user is not linked to an employee record.")
            return redirect("leaves:index")
        response = super().form_valid(form)
        # Trigger workflow if one is configured for this tenant
        try:
            from workflows.services import start_workflow
            start_workflow(
                tenant=self.request.tenant,
                entity_type="leave",
                entity=self.object,
                requested_by=self.request.user,
                summary=f"{self.object.employee.full_name} — {self.object.leave_type.name} ({self.object.from_date}→{self.object.to_date})",
            )
            messages.info(self.request, "Routed through approval workflow.")
        except Exception:
            # If workflow service fails, leave stays in 'pending' status
            pass
        messages.success(self.request, "Leave application submitted for approval.")
        return response


class LeaveApproveView(LoginRequiredMixin, View):
    """Approve or reject a leave application."""

    def get(self, request, pk):
        tenant = request.tenant
        app = get_object_or_404(LeaveApplication, pk=pk, tenant=tenant)
        return render(request, "leaves/approve.html", {"application": app})

    def post(self, request, pk):
        tenant = request.tenant
        app = get_object_or_404(LeaveApplication, pk=pk, tenant=tenant)
        action = request.POST.get("action")
        notes = request.POST.get("notes", "")

        if action not in ("approve", "reject"):
            messages.error(request, "Invalid action.")
            return redirect("leaves:approve", pk=app.pk)

        if action == "approve":
            app.status = "approved"
            # Reduce balance
            year = app.from_date.year
            balance, _ = LeaveBalance.objects.get_or_create(
                tenant=tenant, employee=app.employee, leave_type=app.leave_type, year=year,
                defaults={"opening": 0, "accrued": app.leave_type.max_per_year},
            )
            balance.used += Decimal(str(app.days))
            balance.save()
            app.approver_notes = notes
            messages.success(request, f"Leave approved for {app.employee.full_name}.")
        else:
            app.status = "rejected"
            app.approver_notes = notes
            messages.warning(request, f"Leave rejected for {app.employee.full_name}.")

        app.approved_by = request.user
        app.approved_at = timezone.now()
        app.save()
        return redirect("leaves:index")
