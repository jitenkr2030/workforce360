"""Employee management views."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from core.permissions import role_required
from core.utils import generate_code
from .models import Employee, EmployeeDocument, EmploymentHistory


class EmployeeListView(LoginRequiredMixin, ListView):
    template_name = "employees/list.html"
    paginate_by = 25
    context_object_name = "employees"

    def get_queryset(self):
        qs = Employee.objects.for_tenant(self.request.tenant).filter(is_active=True)
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(
                first_name__icontains=q
            ) | qs.filter(last_name__icontains=q) | qs.filter(employee_code__icontains=q)
        dept = self.request.GET.get("department")
        if dept:
            qs = qs.filter(department_id=dept)
        return qs.select_related("department", "designation", "branch")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from organization.models import Department
        ctx["departments"] = Department.objects.for_tenant(self.request.tenant).filter(is_active=True)
        return ctx


class EmployeeDetailView(LoginRequiredMixin, DetailView):
    template_name = "employees/detail.html"
    context_object_name = "employee"

    def get_queryset(self):
        return Employee.objects.for_tenant(self.request.tenant).select_related(
            "department", "designation", "branch", "company", "reporting_manager",
        )


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            "first_name", "last_name", "date_of_birth", "gender",
            "personal_email", "work_email", "phone",
            "emergency_contact_name", "emergency_contact_phone",
            "present_address", "permanent_address",
            "company", "branch", "department", "designation",
            "reporting_manager", "cost_centre",
            "employee_type", "joining_date", "probation_end_date",
            "pan", "aadhaar", "uan", "pf_number", "esi_number",
            "bank_account_name", "bank_account_number", "bank_ifsc", "bank_name",
        ]
        widgets = {
            "joining_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "probation_end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        from organization.models import Company, Branch, Department, Designation, CostCentre
        if tenant:
            self.fields["company"].queryset = Company.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["designation"].queryset = Designation.objects.for_tenant(tenant)
            self.fields["cost_centre"].queryset = CostCentre.objects.for_tenant(tenant)
            self.fields["reporting_manager"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class EmployeeCreateView(LoginRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    @transaction.atomic
    def form_valid(self, form):
        employee = form.save(commit=False)
        employee.tenant = self.request.tenant
        employee.employee_code = self.request.POST.get("employee_code") or generate_code("EMP")
        employee.save()
        EmploymentHistory.objects.create(
            tenant=employee.tenant,
            employee=employee,
            event_type="joined",
            effective_date=employee.joining_date,
            to_value=f"{employee.department.name} / {employee.designation.name}",
        )
        messages.success(self.request, f"Employee {employee.full_name} added successfully.")
        return redirect("employees:detail", pk=employee.pk)


class EmployeeUpdateView(LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"

    def get_queryset(self):
        return Employee.objects.for_tenant(self.request.tenant)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Employee updated.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("employees:detail", kwargs={"pk": self.object.pk})


class EmployeeDeleteView(LoginRequiredMixin, DeleteView):
    model = Employee
    template_name = "employees/confirm_delete.html"
    success_url = reverse_lazy("employees:index")

    def get_queryset(self):
        return Employee.objects.for_tenant(self.request.tenant)

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.soft_delete()
        messages.success(request, f"{self.object.full_name} has been removed.")
        return redirect(self.success_url)
