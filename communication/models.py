"""
Employee communication module.

Models for company-wide announcements, department notices, internal messaging,
policy acknowledgements.
"""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Announcement(TenantOwnedModel):
    SCOPE = [("all", "All Employees"), ("department", "Department"),
             ("branch", "Branch"), ("role", "Role")]
    title = models.CharField(max_length=200)
    body = models.TextField()
    scope = models.CharField(max_length=12, choices=SCOPE, default="all")
    department = models.ForeignKey(
        "organization.Department", on_delete=models.CASCADE, null=True, blank=True, related_name="announcements",
    )
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.CASCADE, null=True, blank=True, related_name="announcements",
    )
    role = models.ForeignKey(
        "accounts.Role", on_delete=models.CASCADE, null=True, blank=True, related_name="announcements",
    )
    posted_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    is_pinned = models.BooleanField(default=False)
    is_emergency = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Message(TimeStampedModel):
    """Direct message between two users (in-app)."""
    sender = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies")

    class Meta:
        ordering = ["-created_at"]


class PolicyAcknowledgement(TenantOwnedModel):
    """Track when an employee has acknowledged a policy document."""
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="acknowledgements")
    policy_title = models.CharField(max_length=200)
    policy_document = models.FileField(upload_to="policies/", blank=True, null=True)
    acknowledged_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "employee", "policy_title")
