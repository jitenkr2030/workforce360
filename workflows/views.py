"""Workflow views — designer + approval queue + decision."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView

from accounts.models import Role
from core.permissions import role_required
from .models import Workflow, ApprovalStep, ApprovalRequest, ApprovalDecision
from .services import finalize_approval


class WorkflowIndexView(LoginRequiredMixin, TemplateView):
    template_name = "workflows/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        workflows = Workflow.objects.for_tenant(tenant).prefetch_related("steps")
        ctx.update({
            "page_title": "Workflows",
            "workflows": workflows,
            "pending_approvals": ApprovalRequest.objects.for_tenant(tenant).filter(
                status="pending",
            ).select_related("requested_by", "current_step").order_by("-submitted_at"),
        })
        return ctx


class WorkflowDetailView(LoginRequiredMixin, DetailView):
    template_name = "workflows/detail.html"
    context_object_name = "workflow"

    def get_queryset(self):
        return Workflow.objects.for_tenant(self.request.tenant).prefetch_related("steps")


class WorkflowForm(forms.ModelForm):
    class Meta:
        model = Workflow
        fields = ["name", "entity_type", "description", "is_active", "is_default"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})
        self.fields["is_active"].widget.attrs.update({"class": "form-check-input"})
        self.fields["is_default"].widget.attrs.update({"class": "form-check-input"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.tenant = self.request.tenant if hasattr(self, "request") else instance.tenant
        if commit:
            instance.save()
        return instance


class WorkflowCreateView(LoginRequiredMixin, CreateView):
    model = Workflow
    form_class = WorkflowForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("workflows:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Workflow created. Now add approval steps.")
        return super().form_valid(form)


class ApprovalStepForm(forms.ModelForm):
    class Meta:
        model = ApprovalStep
        fields = ["order", "name", "approver_selector", "approver_role",
                  "escalate_after_hours", "can_reject", "is_final"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["approver_role"].queryset = Role.objects.filter(is_staff_role=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})
        self.fields["can_reject"].widget.attrs.update({"class": "form-check-input"})
        self.fields["is_final"].widget.attrs.update({"class": "form-check-input"})


class StepCreateView(LoginRequiredMixin, CreateView):
    model = ApprovalStep
    form_class = ApprovalStepForm
    template_name = "generic/form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        workflow = get_object_or_404(
            Workflow, pk=self.kwargs["workflow_pk"], tenant=self.request.tenant,
        )
        form.instance.tenant = self.request.tenant
        form.instance.workflow = workflow
        messages.success(self.request, "Step added.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("workflows:detail", kwargs={"pk": self.kwargs["workflow_pk"]})


class ApprovalRequestDetailView(LoginRequiredMixin, DetailView):
    template_name = "workflows/approval_detail.html"
    context_object_name = "approval"

    def get_queryset(self):
        return ApprovalRequest.objects.for_tenant(self.request.tenant).select_related(
            "workflow", "current_step", "requested_by",
        )


class ApprovalDecideView(LoginRequiredMixin, View):
    """Approve or reject an ApprovalRequest and trigger entity status update."""

    def post(self, request, pk):
        tenant = request.tenant
        approval = get_object_or_404(ApprovalRequest, pk=pk, tenant=tenant)
        decision = request.POST.get("decision")
        notes = request.POST.get("notes", "")
        if decision not in ("approved", "rejected"):
            messages.error(request, "Invalid decision.")
            return redirect("workflows:approval_detail", pk=approval.pk)

        finalize_approval(
            approval, decision_by=request.user, decision=decision, notes=notes,
        )
        msg = "Approved." if decision == "approved" else "Rejected."
        messages.success(request, msg)
        return redirect("workflows:index")
