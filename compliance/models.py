"""Compliance & statutory management."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class ComplianceRule(TenantOwnedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    jurisdiction = models.CharField(max_length=80, default="India")
    category = models.CharField(max_length=60, default="labour_law")
    min_frequency_days = models.PositiveIntegerField(default=365)

    objects = TenantManager()


class ComplianceRecord(TenantOwnedModel):
    STATUS = [("compliant", "Compliant"), ("non_compliant", "Non Compliant"),
              ("pending", "Pending"), ("in_review", "In Review")]
    rule = models.ForeignKey(ComplianceRule, on_delete=models.PROTECT, related_name="records")
    reference = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=14, choices=STATUS, default="pending")
    last_checked = models.DateField(null=True, blank=True)
    next_due = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()


class FilingReminder(TenantOwnedModel):
    reminder_date = models.DateField()
    description = models.CharField(max_length=200)
    jurisdiction = models.CharField(max_length=80, default="India")
    completed = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        ordering = ["reminder_date"]


class LicenceRegistration(TenantOwnedModel):
    name = models.CharField(max_length=200)
    licence_number = models.CharField(max_length=80)
    issuing_authority = models.CharField(max_length=200)
    issued_at = models.DateField(null=True, blank=True)
    expires_at = models.DateField(null=True, blank=True)
    document = models.FileField(upload_to="compliance/", blank=True, null=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-expires_at"]
