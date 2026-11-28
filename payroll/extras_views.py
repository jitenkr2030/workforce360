"""Payroll extensions — salary advance + reimbursement UI."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, TemplateView

from core.crud import TenantScopedCRUDMixin, export_queryset_csv
from employees.models import Employee
from .models import SalaryAdvance, Reimbursement


class PayrollExtrasIndexView(LoginRequiredMixin, TemplateView):
    template_name = "payroll/extras.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        ctx.update({
            "page_title": "Advances & Reimbursements",
            "advances": SalaryAdvance.objects.for_tenant(tenant).select_related("employee").order_by("-requested_at")[:20],
            "reimbursements": Reimbursement.objects.for_tenant(tenant).select_related("employee").order_by("-requested_at")[:20],
        })
        return ctx


class SalaryAdvanceForm(forms.ModelForm):
    class Meta:
        model = SalaryAdvance
        fields = ["employee", "amount", "requested_for_month", "reason", "repayment_installments"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["requested_for_month"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class SalaryAdvanceCreateView(LoginRequiredMixin, CreateView):
    model = SalaryAdvance
    form_class = SalaryAdvanceForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("payroll:extras")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Salary advance requested.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Salary Advance Request"
        ctx["list_url"] = "payroll:extras"
        return ctx


class ReimbursementForm(forms.ModelForm):
    class Meta:
        model = Reimbursement
        fields = ["employee", "amount", "reason"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class ReimbursementCreateView(LoginRequiredMixin, CreateView):
    model = Reimbursement
    form_class = ReimbursementForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("payroll:extras")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Reimbursement requested.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Reimbursement Request"
        ctx["list_url"] = "payroll:extras"
        return ctx
