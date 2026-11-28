from django.contrib import admin

from .models import Workflow, ApprovalStep, ApprovalRequest, ApprovalDecision


class ApprovalStepInline(admin.TabularInline):
    model = ApprovalStep
    extra = 0


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "entity_type", "tenant", "is_active", "is_default")
    list_filter = ("entity_type", "is_active", "is_default")
    inlines = [ApprovalStepInline]


@admin.register(ApprovalStep)
class ApprovalStepAdmin(admin.ModelAdmin):
    list_display = ("workflow", "order", "name", "approver_selector", "is_final")
    list_filter = ("approver_selector",)


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "entity_id", "status", "requested_by", "submitted_at", "current_step")
    list_filter = ("status", "entity_type")
    date_hierarchy = "submitted_at"


@admin.register(ApprovalDecision)
class ApprovalDecisionAdmin(admin.ModelAdmin):
    list_display = ("approval_request", "decision_by", "decision", "decided_at")
    list_filter = ("decision",)
