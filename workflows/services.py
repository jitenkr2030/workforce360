"""
Workflow integration service.

Wires ApprovalRequest into actual business entities (leave, expense, advance,
attendance regularization, asset request). When a request is approved/rejected
through the workflow, the corresponding entity status is updated.
"""
from django.utils import timezone

from workflows.models import (
    Workflow, ApprovalRequest, ApprovalDecision,
    submit_for_approval, approve, reject,
)


# Map entity_type -> model + status field
ENTITY_REGISTRY = {}


def register_entity(entity_type, *, model, status_field="status", approved_value="approved",
                    rejected_value="rejected", on_approve=None, on_reject=None):
    """Register a model so the workflow engine can update its status."""
    ENTITY_REGISTRY[entity_type] = {
        "model": model,
        "status_field": status_field,
        "approved_value": approved_value,
        "rejected_value": rejected_value,
        "on_approve": on_approve,
        "on_reject": on_reject,
    }


def get_workflow(tenant, entity_type):
    """Find the active default workflow for an entity type."""
    return (
        Workflow.objects.for_tenant(tenant)
        .filter(entity_type=entity_type, is_active=True)
        .order_by("-is_default", "id")
        .first()
    )


def start_workflow(*, tenant, entity_type, entity, requested_by, summary="", metadata=None):
    """
    Create an ApprovalRequest linked to `entity` and trigger the first step.

    Returns the ApprovalRequest (or None if no workflow configured — caller
    should then auto-approve).
    """
    wf = get_workflow(tenant, entity_type)
    if wf is None:
        # No workflow — auto-approve by setting status directly
        reg = ENTITY_REGISTRY.get(entity_type)
        if reg:
            setattr(entity, reg["status_field"], reg["approved_value"])
            entity.save()
        return None
    return submit_for_approval(
        tenant=tenant, workflow=wf, entity_type=entity_type,
        entity_id=entity.pk, requested_by=requested_by,
        summary=summary, metadata=metadata or {},
    )


def finalize_approval(approval_request, *, decision_by, decision, notes=""):
    """Approve or reject; updates the linked entity's status."""
    if decision == "approved":
        approve(approval_request, decision_by=decision_by, notes=notes)
        new_status = "approved"
    else:
        reject(approval_request, decision_by=decision_by, notes=notes)
        new_status = "rejected"

    reg = ENTITY_REGISTRY.get(approval_request.entity_type)
    if reg is None:
        return approval_request

    model = reg["model"]
    try:
        entity = model.objects.get(pk=approval_request.entity_id)
    except model.DoesNotExist:
        return approval_request

    value = reg["approved_value"] if decision == "approved" else reg["rejected_value"]
    setattr(entity, reg["status_field"], value)
    entity.save()

    if decision == "approved" and reg["on_approve"]:
        reg["on_approve"](entity, decision_by)
    elif decision == "rejected" and reg["on_reject"]:
        reg["on_reject"](entity, decision_by)

    return approval_request


def register_defaults():
    """Register all built-in entities (called at import time)."""
    # Leave
    from leaves.models import LeaveApplication
    register_entity(
        "leave", model=LeaveApplication, status_field="status",
        approved_value="approved", rejected_value="rejected",
        on_approve=_apply_leave_approval,
    )
    # Expense
    from expenses.models import ExpenseClaim
    register_entity(
        "expense", model=ExpenseClaim, status_field="status",
        approved_value="approved", rejected_value="rejected",
    )
    # Attendance regularization — no entity table, no-op
    # Advance
    from payroll.models import SalaryAdvance
    register_entity(
        "advance", model=SalaryAdvance, status_field="status",
        approved_value="approved", rejected_value="rejected",
    )
    # Reimbursement
    from payroll.models import Reimbursement
    register_entity(
        "reimbursement", model=Reimbursement, status_field="status",
        approved_value="approved", rejected_value="rejected",
    )


def _apply_leave_approval(leave, decision_by):
    """When leave is approved, deduct from the employee's leave balance."""
    from decimal import Decimal
    from leaves.models import LeaveBalance
    balance, _ = LeaveBalance.objects.get_or_create(
        tenant=leave.tenant, employee=leave.employee,
        leave_type=leave.leave_type, year=leave.from_date.year,
        defaults={"opening": leave.leave_type.max_per_year, "accrued": 0, "used": 0},
    )
    balance.used += Decimal(str(leave.days))
    balance.save()
    leave.approved_by = decision_by
    leave.approved_at = timezone.now()
    leave.save()


# Auto-register on import
register_defaults()
