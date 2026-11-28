"""Payroll views."""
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
from django.views.generic import ListView, TemplateView, DetailView, CreateView

from core.permissions import role_required
from core.utils import month_range, inr
from employees.models import Employee
from tenants.models import Organization
from .models import PayrollRun, Payslip, SalaryStructure, EmployeeSalaryStructure
from .services import run_payroll


class PayrollIndexView(LoginRequiredMixin, TemplateView):
    template_name = "payroll/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        runs = PayrollRun.objects.for_tenant(tenant).order_by("-pay_period_start")
        ctx.update({
            "page_title": "Payroll",
            "runs": runs[:20],
            "payslips_recent": Payslip.objects.for_tenant(tenant).order_by("-generated_at")[:15],
            "total_paid_ytd": inr(sum(
                (r.total_net for r in runs.filter(status="paid", pay_period_end__year=dt.date.today().year)),
                Decimal("0"),
            )),
        })
        return ctx


class PayrollRunForm(forms.Form):
    name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={"class": "form-control"}))
    pay_period_start = forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    pay_period_end = forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    pay_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    branch = forms.ChoiceField(required=False, widget=forms.Select(attrs={"class": "form-select"}))

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            from organization.models import Branch
            choices = [("", "All branches")] + [
                (b.id, b.name) for b in Branch.objects.for_tenant(tenant).filter(is_active=True)
            ]
            self.fields["branch"].choices = choices

    def clean(self):
        cd = super().clean()
        if cd.get("pay_period_start") and cd.get("pay_period_end"):
            if cd["pay_period_end"] < cd["pay_period_start"]:
                raise forms.ValidationError("End date must be after start date.")
        return cd


class PayrollRunView(LoginRequiredMixin, View):
    """Launch a new payroll run."""

    def get(self, request):
        from organization.models import Branch
        tenant = request.tenant
        first, last = month_range()
        form = PayrollRunForm(tenant=tenant, initial={
            "name": f"Payroll {first.strftime('%b %Y')}",
            "pay_period_start": first,
            "pay_period_end": last,
            "pay_date": last + dt.timedelta(days=5),
        })
        return render(request, "payroll/run_form.html", {
            "form": form,
            "recent_runs": PayrollRun.objects.for_tenant(tenant).order_by("-pay_period_start")[:5],
        })

    def post(self, request):
        tenant = request.tenant
        form = PayrollRunForm(request.POST, tenant=tenant)
        if not form.is_valid():
            return render(request, "payroll/run_form.html", {"form": form})

        from organization.models import Branch
        branch = None
        if form.cleaned_data.get("branch"):
            branch = Branch.objects.get(id=form.cleaned_data["branch"], tenant=tenant)

        run = PayrollRun.objects.create(
            tenant=tenant,
            name=form.cleaned_data["name"],
            pay_period_start=form.cleaned_data["pay_period_start"],
            pay_period_end=form.cleaned_data["pay_period_end"],
            pay_date=form.cleaned_data["pay_date"],
            branch=branch,
            status="draft",
        )

        run_payroll(run, processed_by=request.user)
        run.refresh_from_db()
        messages.success(
            request,
            f"Payroll processed for {run.total_employees} employees. Net payable: {inr(run.total_net)}.",
        )
        return redirect("payroll:run_detail", pk=run.pk)


class PayrollRunDetailView(LoginRequiredMixin, DetailView):
    template_name = "payroll/run_detail.html"
    context_object_name = "run"

    def get_queryset(self):
        return PayrollRun.objects.for_tenant(self.request.tenant)


class PayslipDetailView(LoginRequiredMixin, DetailView):
    template_name = "payroll/payslip.html"
    context_object_name = "payslip"

    def get_queryset(self):
        tenant = self.request.tenant
        qs = Payslip.objects.for_tenant(tenant)
        # Employees see only their own payslips
        if not self.request.user.is_superuser:
            code = self.request.user.role.code if self.request.user.role_id else None
            if code == "employee":
                try:
                    me = Employee.objects.get(user=self.request.user, tenant=tenant)
                    qs = qs.filter(employee=me)
                except Employee.DoesNotExist:
                    qs = qs.none()
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        payslip = self.object
        components = payslip.components or {}
        ctx["earnings"] = [
            {"label": v["label"], "amount": v["amount"]}
            for v in components.values() if v.get("type") == "earning"
        ]
        ctx["deductions"] = [
            {"label": v["label"], "amount": v["amount"]}
            for v in components.values() if v.get("type") == "deduction"
        ]
        ctx["gross_display"] = inr(payslip.gross_earnings)
        ctx["deductions_display"] = inr(payslip.total_deductions)
        ctx["net_display"] = inr(payslip.net_pay)
        return ctx
