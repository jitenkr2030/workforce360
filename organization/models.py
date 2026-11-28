"""
Organization: Company, Branch, Department, Designation, CostCentre.

Hierarchy:
    Organization (tenant)
      └── Company (legal entity) — optional, defaults to a single company
            └── Branch (location)
                  └── Department
                        └── Designation (job title / grade)
"""
from django.db import models

from core.models import TenantOwnedModel, SoftDeleteModel
from core.managers import TenantManager


class Company(TenantOwnedModel, SoftDeleteModel):
    """A legal entity within the tenant. Many SMEs only have one."""
    name = models.CharField(max_length=160)
    legal_name = models.CharField(max_length=200, blank=True)
    pan = models.CharField(max_length=20, blank=True)
    gst = models.CharField(max_length=20, blank=True)
    cin = models.CharField(max_length=24, blank=True)
    address = models.TextField(blank=True)
    is_head_office = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]
        unique_together = ("tenant", "name")

    def __str__(self):
        return self.name


class Branch(TenantOwnedModel, SoftDeleteModel):
    """A physical office / location."""
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="branches")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    pincode = models.CharField(max_length=12, blank=True)
    country = models.CharField(max_length=80, default="India")
    timezone = models.CharField(max_length=60, default="Asia/Kolkata")
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    geofence_radius_m = models.PositiveIntegerField(default=200)
    is_headquarters = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]
        unique_together = ("tenant", "company", "name")

    def __str__(self):
        return f"{self.name} ({self.company.name})"


class Department(TenantOwnedModel, SoftDeleteModel):
    """A department within a branch (or tenant-wide if branch is null)."""
    branch = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="departments",
    )
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="sub_departments",
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    head = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="headed_departments",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["name"]
        unique_together = ("tenant", "name")

    def __str__(self):
        return self.name


class Designation(TenantOwnedModel):
    """Job title and grade — used in employee and payroll."""
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20, blank=True)
    grade = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    reports_to = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="subordinates",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["name"]
        unique_together = ("tenant", "name")

    def __str__(self):
        return self.name


class CostCentre(TenantOwnedModel):
    """Used by payroll & expense reports for grouping."""
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class HolidayCalendar(TenantOwnedModel):
    """Per-tenant list of paid holidays."""
    name = models.CharField(max_length=120)
    date = models.DateField()
    is_optional = models.BooleanField(default=False)
    is_restricted = models.BooleanField(default=False)
    branch = models.ForeignKey(
        Branch, on_delete=models.CASCADE, null=True, blank=True, related_name="holidays",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["-date"]
        unique_together = ("tenant", "date", "name")

    def __str__(self):
        return f"{self.name} ({self.date:%Y-%m-%d})"
