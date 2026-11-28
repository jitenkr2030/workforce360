"""Tasks & projects views."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, TemplateView

from core.utils import generate_code
from employees.models import Employee
from .models import Project, Task


class TasksIndexView(LoginRequiredMixin, TemplateView):
    template_name = "tasks/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        tasks = Task.objects.for_tenant(tenant).select_related(
            "assigned_to", "project", "department",
        ).order_by("-created_at")
        ctx.update({
            "page_title": "Tasks & Projects",
            "tasks": tasks[:25],
            "open_count": tasks.filter(status__in=("todo", "in_progress", "blocked")).count(),
            "completed_count": tasks.filter(status="done").count(),
            "overdue_count": tasks.filter(due_date__lt=__import__("datetime").date.today()).exclude(status="done").count(),
            "projects": Project.objects.for_tenant(tenant).order_by("-created_at")[:8],
        })
        return ctx


class TaskDetailView(LoginRequiredMixin, DetailView):
    template_name = "tasks/detail.html"
    context_object_name = "task"

    def get_queryset(self):
        return Task.objects.for_tenant(self.request.tenant).select_related(
            "assigned_to", "assigned_by", "project", "department",
        )


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "project", "assigned_to", "priority", "status",
                  "due_date", "estimated_hours"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["project"].queryset = Project.objects.for_tenant(tenant)
            self.fields["assigned_to"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["due_date"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.tenant = self.tenant
        instance.assigned_by = None  # optionally linked later
        if commit:
            instance.save()
        return instance


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/form.html"
    success_url = reverse_lazy("tasks:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Task created.")
        return super().form_valid(form)
