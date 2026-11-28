"""Employee lifecycle views — probation, transfer, resignation, exit."""
import datetime as dt
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .lifecycle_models import (
    ProbationReview, TransferRequest, ResignationRequest,
    ExitClearance, FullAndFinalSettlement,
)


class LifecycleIndexView(LoginRequiredMixin, TemplateView):
    template_name = "employees/lifecycle.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        today = dt.date.today()
        # Probation ending in next 30 days
        ending_probation = Employee.objects.for_tenant(tenant).filter(
            employee_type="probation",
            probation_end_date__lte=today + dt.timedelta(days=30),
            is_active=True,
        )
        ctx.update({
            "page_title": "Employee Lifecycle",
            "ending_probation": ending_probation,
            "pending_transfers": TransferRequest.objects.for_tenant(tenant).filter(status="pending"),
            "pending_resignations": ResignationRequest.objects.for_tenant(tenant).filter(status="submitted"),
            "open_exits": ResignationRequest.objects.for_tenant(tenant).filter(status="accepted"),
        })
        return ctx


class ProbationReviewForm(forms.ModelForm):
    class Meta:
        model = ProbationReview
        fields = ["employee", "scheduled_date", "rating", "notes"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(
                employee_type="probation", is_active=True,
            )
        self.fields["scheduled_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class ProbationReviewCreateView(LoginRequiredMixin, CreateView):
    model = ProbationReview
    form_class = ProbationReviewForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("employees:lifecycle")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Probation review scheduled.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Schedule Probation Review"
        ctx["list_url"] = "employees:lifecycle"
        return ctx


class ConfirmProbationView(LoginRequiredMixin, View):
    """Mark a probation review as confirmed/extended/terminated and update employee."""

    def post(self, request, pk):
        tenant = request.tenant
        review = ProbationReview.objects.get(pk=pk, tenant=tenant)
        outcome = request.POST.get("outcome")
        if outcome not in ("confirmed", "extended", "terminated"):
            messages.error(request, "Invalid outcome.")
            return redirect("employees:lifecycle")
        review.outcome = outcome
        review.confirmed_by = request.user
        review.confirmed_at = timezone.now()
        review.save()
        emp = review.employee
        if outcome == "confirmed":
            emp.employee_type = "permanent"
            emp.confirmation_date = dt.date.today()
        elif outcome == "terminated":
            emp.status = "terminated"
            emp.exit_date = dt.date.today()
        emp.save()
        messages.success(request, f"Probation {outcome} for {emp.full_name}.")
        return redirect("employees:lifecycle")


class TransferForm(forms.ModelForm):
    class Meta:
        model = TransferRequest
        fields = ["employee", "from_branch", "to_branch", "from_department",
                  "to_department", "effective_date", "reason"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            from organization.models import Branch, Department
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["from_branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["to_branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["from_department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["to_department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["effective_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class TransferCreateView(LoginRequiredMixin, CreateView):
    model = TransferRequest
    form_class = TransferForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("employees:lifecycle")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Transfer request submitted.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Transfer Request"
        ctx["list_url"] = "employees:lifecycle"
        return ctx


class ApproveTransferView(LoginRequiredMixin, View):
    def post(self, request, pk):
        tenant = request.tenant
        transfer = TransferRequest.objects.get(pk=pk, tenant=tenant)
        action = request.POST.get("action")
        if action == "approve":
            transfer.status = "approved"
            transfer.approved_by = request.user
            transfer.approved_at = timezone.now()
            transfer.save()
            # Apply the transfer to the employee
            emp = transfer.employee
            emp.branch = transfer.to_branch
            if transfer.to_department_id:
                emp.department = transfer.to_department
            emp.save()
            messages.success(request, f"Transfer approved for {emp.full_name}.")
        elif action == "reject":
            transfer.status = "rejected"
            transfer.approved_by = request.user
            transfer.approved_at = timezone.now()
            transfer.save()
            messages.warning(request, "Transfer rejected.")
        return redirect("employees:lifecycle")


class ResignationForm(forms.ModelForm):
    class Meta:
        model = ResignationRequest
        fields = ["employee", "notice_date", "last_working_day", "reason"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["notice_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        self.fields["last_working_day"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class ResignationCreateView(LoginRequiredMixin, CreateView):
    model = ResignationRequest
    form_class = ResignationForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("employees:lifecycle")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Resignation submitted.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Submit Resignation"
        ctx["list_url"] = "employees:lifecycle"
        return ctx


class AcceptResignationView(LoginRequiredMixin, View):
    """Accept a resignation and initiate exit clearance + settlement."""

    def post(self, request, pk):
        tenant = request.tenant
        res = ResignationRequest.objects.get(pk=pk, tenant=tenant)
        action = request.POST.get("action")
        if action == "accept":
            res.status = "accepted"
            res.accepted_by = request.user
            res.accepted_at = timezone.now()
            res.save()
            # Initiate exit clearance + settlement
            ExitClearance.objects.get_or_create(
                tenant=tenant, resignation=res,
                defaults={},
            )
            FullAndFinalSettlement.objects.get_or_create(
                tenant=tenant, resignation=res,
                defaults={"unpaid_salary": Decimal("0"), "bonus_payable": Decimal("0"),
                          "leave_encashment": Decimal("0"), "gratuity": Decimal("0"),
                          "recoveries": Decimal("0"), "notice_period_shortfall": Decimal("0")},
            )
            # Mark employee in notice period
            emp = res.employee
            emp.status = "notice"
            emp.exit_date = res.last_working_day
            emp.save()
            messages.success(request, f"Resignation accepted for {emp.full_name}. Exit clearance initiated.")
        elif action == "reject":
            res.status = "rejected"
            res.accepted_by = request.user
            res.accepted_at = timezone.now()
            res.save()
            messages.warning(request, "Resignation rejected.")
        return redirect("employees:lifecycle")
