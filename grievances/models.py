"""Grievance & disciplinary management."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class Grievance(TenantOwnedModel):
    CATEGORY = [
        ("workplace", "Workplace Issue"),
        ("harassment", "Harassment"),
        ("discrimination", "Discrimination"),
        ("compensation", "Compensation"),
        ("manager", "Manager Issue"),
        ("policy", "Policy Concern"),
        ("other", "Other"),
    ]
    STATUS = [
        ("submitted", "Submitted"), ("under_investigation", "Under Investigation"),
        ("hearing_scheduled", "Hearing Scheduled"), ("resolved", "Resolved"),
        ("closed", "Closed"), ("withdrawn", "Withdrawn"),
    ]
    PRIORITY = [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")]

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=CATEGORY, default="workplace")
    raised_by = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    against_employee = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    description = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY, default="medium")
    status = models.CharField(max_length=20, choices=STATUS, default="submitted", db_index=True)
    is_confidential = models.BooleanField(default=True)
    raised_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    resolution = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-raised_at"]


class DisciplinaryCase(TenantOwnedModel):
    TYPE = [("warning", "Warning"), ("show_cause", "Show Cause Notice"),
            ("suspension", "Suspension"), ("termination", "Termination")]
    STATUS = [("open", "Open"), ("hearing", "Hearing"), ("closed", "Closed")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.PROTECT, related_name="disciplinary_cases")
    case_type = models.CharField(max_length=20, choices=TYPE, default="warning")
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS, default="open")
    opened_at = models.DateField(auto_now_add=True)
    closed_at = models.DateField(null=True, blank=True)
    outcome = models.TextField(blank=True)

    objects = TenantManager()


class Investigation(TenantOwnedModel):
    case = models.ForeignKey(DisciplinaryCase, on_delete=models.CASCADE, related_name="investigations")
    investigator = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    started_at = models.DateField()
    completed_at = models.DateField(null=True, blank=True)
    findings = models.TextField(blank=True)

    objects = TenantManager()
