"""Asset & equipment management."""
from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager


class AssetCategory(TenantOwnedModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")


class Asset(TenantOwnedModel):
    STATUS = [
        ("in_stock", "In Stock"), ("allocated", "Allocated"),
        ("under_repair", "Under Repair"), ("lost", "Lost"),
        ("damaged", "Damaged"), ("scrapped", "Scrapped"),
    ]
    name = models.CharField(max_length=160)
    asset_tag = models.CharField(max_length=60, unique=True)
    category = models.ForeignKey(AssetCategory, on_delete=models.PROTECT, related_name="assets")
    serial_number = models.CharField(max_length=120, blank=True)
    make = models.CharField(max_length=80, blank=True)
    model = models.CharField(max_length=80, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    current_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=14, choices=STATUS, default="in_stock", db_index=True)
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="assets",
    )
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]


class AssetAssignment(TenantOwnedModel):
    employee = models.ForeignKey("employees.Employee", on_delete=models.PROTECT, related_name="asset_assignments")
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="assignments")
    assigned_at = models.DateField()
    returned_at = models.DateField(null=True, blank=True)
    condition_at_assignment = models.CharField(max_length=20, default="good")
    condition_at_return = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-assigned_at"]


class AssetMaintenance(TenantOwnedModel):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="maintenance_records")
    description = models.TextField()
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vendor = models.CharField(max_length=160, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)

    objects = TenantManager()
