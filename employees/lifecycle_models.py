"""
Employee lifecycle models — probation, transfer, resignation, exit clearance.

These extend the core Employee model with workflow-driven status transitions.
"""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class ProbationReview(TenantOwnedModel):
    STATUS = [("pending", "Pending"), ("confirmed", "Confirmed"),
              ("extended", "Extended"), ("terminated", "Terminated")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="probation_reviews")
    scheduled_date = models.DateField()
    outcome = models.CharField(max_length=14, choices=STATUS, default="pending")
    rating = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    confirmed_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    confirmed_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-scheduled_date"]


class TransferRequest(TenantOwnedModel):
    STATUS = [("pending", "Pending"), ("approved", "Approved"),
              ("rejected", "Rejected"), ("completed", "Completed")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="transfer_requests")
    from_branch = models.ForeignKey("organization.Branch", on_delete=models.PROTECT, related_name="transfers_out")
    to_branch = models.ForeignKey("organization.Branch", on_delete=models.PROTECT, related_name="transfers_in")
    from_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT, related_name="transfers_out", null=True, blank=True)
    to_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT, related_name="transfers_in", null=True, blank=True)
    effective_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=12, choices=STATUS, default="pending")
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]


class ResignationRequest(TenantOwnedModel):
    STATUS = [("submitted", "Submitted"), ("accepted", "Accepted"),
              ("rejected", "Rejected"), ("withdrawn", "Withdrawn")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="resignation_requests")
    notice_date = models.DateField()
    last_working_day = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=12, choices=STATUS, default="submitted")
    accepted_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    accepted_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]


class ExitClearance(TenantOwnedModel):
    """Checklist of clearances needed before an employee exits."""
    resignation = models.OneToOneField(ResignationRequest, on_delete=models.CASCADE, related_name="clearance")
    pending_dues = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    asset_return_complete = models.BooleanField(default=False)
    knowledge_transfer_complete = models.BooleanField(default=False)
    handover_document = models.FileField(upload_to="exit/handover/", blank=True, null=True)
    is_complete = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()


class FullAndFinalSettlement(TenantOwnedModel):
    """Computed when an employee exits."""
    resignation = models.OneToOneField(ResignationRequest, on_delete=models.CASCADE, related_name="settlement")
    unpaid_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bonus_payable = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    leave_encashment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gratuity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    recoveries = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notice_period_shortfall = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_payable = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_recoverable = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_at = models.DateTimeField(null=True, blank=True)
    is_paid = models.BooleanField(default=False)

    objects = TenantManager()
