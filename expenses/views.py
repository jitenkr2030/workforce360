"""Expense management views."""
import datetime as dt
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, TemplateView

from core.utils import generate_code
from employees.models import Employee
from .models import ExpenseCategory, ExpenseClaim


class ExpensesIndexView(LoginRequiredMixin, TemplateView):
    template_name = "expenses/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        claims = ExpenseClaim.objects.for_tenant(tenant).select_related("employee", "category").order_by("-submitted_at")
        ctx.update({
            "page_title": "Expenses",
            "claims": claims[:30],
            "pending_count": claims.filter(status="submitted").count(),
            "approved_count": claims.filter(status="approved").count(),
            "total_amount": sum((c.amount for c in claims.filter(status="approved")), Decimal("0")),
        })
        return ctx


class ExpenseClaimForm(forms.ModelForm):
    class Meta:
        model = ExpenseClaim
        fields = ["category", "amount", "incurred_date", "description", "receipt"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["category"].queryset = ExpenseCategory.objects.for_tenant(tenant)
        self.fields["incurred_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.tenant = self.tenant
        if commit:
            instance.save()
        return instance


class ExpenseCreateView(LoginRequiredMixin, CreateView):
    model = ExpenseClaim
    form_class = ExpenseClaimForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("expenses:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        tenant = self.request.tenant
        try:
            employee = Employee.objects.get(user=self.request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.error(self.request, "Your user is not linked to an employee record.")
            return redirect("expenses:index")
        form.instance.employee = employee
        form.instance.branch = employee.branch
        form.instance.status = "submitted"
        messages.success(self.request, "Expense claim submitted.")
        return super().form_valid(form)
