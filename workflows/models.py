"""
Workflow & approval engine.

Organizations design their own approval processes without code changes:

    Workflow(name="Leave Approval", entity_type="leave")
      └── ApprovalStep(order=1, approver_role="reporting_manager")
      └── ApprovalStep(order=2, approver_role="hr_admin")

When a request is submitted, an ApprovalRequest is created and the first step's
approver gets notified. The next step auto-advances when the current one is
approved. Rejection sends the request back to the requester with a reason.
"""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Workflow(TenantOwnedModel):
    ENTITY_TYPES = [
        ("leave", "Leave Application"),
        ("attendance_regularization", "Attendance Regularization"),
        ("expense", "Expense Claim"),
        ("advance", "Salary Advance"),
        ("reimbursement", "Reimbursement"),
        ("payroll", "Payroll Run"),
        ("recruitment", "Recruitment"),
        ("asset_request", "Asset Request"),
        ("purchase", "Purchase Request"),
        ("performance_review", "Performance Review"),
        ("grievance", "Grievance"),
    ]

    name = models.CharField(max_length=120)
    entity_type = models.CharField(max_length=40, choices=ENTITY_TYPES, db_index=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "entity_type", "name")
        ordering = ["entity_type", "name"]

    def __str__(self):
        return self.name


class ApprovalStep(TenantOwnedModel):
    APPROVER_SELECTORS = [
        ("role", "By Role"),
        ("reporting_manager", "Reporting Manager"),
        ("department_head", "Department Head"),
        ("branch_manager", "Branch Manager"),
        ("specific_user", "Specific User"),
        ("self", "Self (Initiator)"),
    ]
    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField()
    name = models.CharField(max_length=120)
    approver_selector = models.CharField(max_length=20, choices=APPROVER_SELECTORS, default="role")
    approver_role = models.ForeignKey(
        "accounts.Role", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    approver_user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    escalate_after_hours = models.PositiveIntegerField(default=0)
    escalate_to_role = models.ForeignKey(
        "accounts.Role", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", related_query_name="+",
    )
    can_reject = models.BooleanField(default=True)
    is_final = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        ordering = ["order"]
        unique_together = ("tenant", "workflow", "order")


class ApprovalRequest(TenantOwnedModel):
    STATUS = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
        ("escalated", "Escalated"),
    ]

    workflow = models.ForeignKey(Workflow, on_delete=models.PROTECT, related_name="requests")
    entity_type = models.CharField(max_length=40, db_index=True)
    entity_id = models.PositiveIntegerField(db_index=True)
    summary = models.CharField(max_length=240, blank=True)
    requested_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    current_step = models.ForeignKey(
        ApprovalStep, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    status = models.CharField(max_length=12, choices=STATUS, default="pending", db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    final_decision_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
        ]

    def __str__(self):
        return f"{self.entity_type} #{self.entity_id} ({self.status})"


class ApprovalDecision(TimeStampedModel):
    DECISIONS = [("approved", "Approved"), ("rejected", "Rejected"), ("escalated", "Escalated")]
    approval_request = models.ForeignKey(ApprovalRequest, on_delete=models.CASCADE, related_name="decisions")
    step = models.ForeignKey(ApprovalStep, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    decision_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    decision = models.CharField(max_length=10, choices=DECISIONS)
    notes = models.TextField(blank=True)
    decided_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-decided_at"]


# --------------------------------------------------------------------------- #
# Service helpers
# --------------------------------------------------------------------------- #
def submit_for_approval(*, tenant, workflow, entity_type, entity_id,
                       requested_by, summary="", metadata=None):
    """Create an ApprovalRequest positioned at the first step."""
    first_step = workflow.steps.order_by("order").first()
    req = ApprovalRequest.objects.create(
        tenant=tenant,
        workflow=workflow,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        requested_by=requested_by,
        current_step=first_step,
        status="pending",
        metadata=metadata or {},
    )
    return req


def approve(approval_request, *, decision_by, notes=""):
    """Advance or finalize the request."""
    from django.utils import timezone
    req = approval_request
    ApprovalDecision.objects.create(
        approval_request=req,
        step=req.current_step,
        decision_by=decision_by,
        decision="approved",
        notes=notes,
    )
    next_step = (
        req.workflow.steps.filter(order__gt=req.current_step.order).order_by("order").first()
    )
    if next_step:
        req.current_step = next_step
        req.save()
    else:
        req.status = "approved"
        req.final_decision_at = timezone.now()
        req.save()
    return req


def reject(approval_request, *, decision_by, notes=""):
    from django.utils import timezone
    ApprovalDecision.objects.create(
        approval_request=approval_request,
        step=approval_request.current_step,
        decision_by=decision_by,
        decision="rejected",
        notes=notes,
    )
    approval_request.status = "rejected"
    approval_request.final_decision_at = timezone.now()
    approval_request.save()
    return approval_request
