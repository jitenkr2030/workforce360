"""Performance views — KPIs + review cycles + reviews."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView

from core.crud import TenantScopedCRUDMixin, export_queryset_csv
from employees.models import Employee
from .models import KPI, ReviewCycle, Review, Feedback


class PerformanceIndexView(LoginRequiredMixin, TemplateView):
    template_name = "performance/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        ctx.update({
            "page_title": "Performance",
            "kpis": KPI.objects.for_tenant(tenant)[:25],
            "cycles": ReviewCycle.objects.for_tenant(tenant),
            "reviews": Review.objects.for_tenant(tenant).select_related(
                "employee", "reviewer", "cycle",
            )[:25],
        })
        return ctx


class KPIForm(forms.ModelForm):
    class Meta:
        model = KPI
        fields = ["name", "description", "target", "weight_percent", "department"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            from organization.models import Department
            self.fields["department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class KPICreateView(LoginRequiredMixin, CreateView):
    model = KPI
    form_class = KPIForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("performance:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "KPI created.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New KPI"
        ctx["list_url"] = "performance:index"
        return ctx


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["employee", "cycle", "reviewer", "status", "rating",
                  "self_assessment", "manager_assessment", "improvement_plan",
                  "promotion_recommendation"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["reviewer"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["cycle"].queryset = ReviewCycle.objects.for_tenant(tenant)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class ReviewCreateView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("performance:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Review created.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Performance Review"
        ctx["list_url"] = "performance:index"
        return ctx


class ReviewDetailView(LoginRequiredMixin, DetailView):
    template_name = "performance/review_detail.html"
    context_object_name = "review"

    def get_queryset(self):
        return Review.objects.for_tenant(self.request.tenant).select_related(
            "employee", "reviewer", "cycle",
        )
