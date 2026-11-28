"""Recruitment views."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, TemplateView

from employees.models import Employee
from .models import Job, Candidate, JobApplication


class RecruitmentIndexView(LoginRequiredMixin, TemplateView):
    template_name = "recruitment/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        jobs = Job.objects.for_tenant(tenant).select_related("department", "designation").order_by("-posted_at")
        ctx.update({
            "page_title": "Recruitment",
            "jobs": jobs[:25],
            "open_jobs": jobs.filter(status="open").count(),
            "total_candidates": Candidate.objects.for_tenant(tenant).count(),
            "applications": JobApplication.objects.for_tenant(tenant).order_by("-applied_at")[:10],
        })
        return ctx


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "department", "designation", "branch", "description", "requirements",
                  "openings", "experience_years_min", "experience_years_max",
                  "salary_min", "salary_max", "closing_date", "status", "is_public"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        from organization.models import Department, Designation, Branch
        if tenant:
            self.fields["department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["designation"].queryset = Designation.objects.for_tenant(tenant)
            self.fields["branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["closing_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.tenant = self.tenant
        if commit:
            instance.save()
        return instance


class JobCreateView(LoginRequiredMixin, CreateView):
    model = Job
    form_class = JobForm
    template_name = "recruitment/form.html"
    success_url = reverse_lazy("recruitment:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Job posted.")
        return super().form_valid(form)
