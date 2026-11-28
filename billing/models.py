"""
SaaS subscription & billing.

The Organization + Subscription models live in `tenants` (the Subscription is
the actual billing record). This app exposes:

    Plan           — platform-level plans
    Payment        — recorded payment against an invoice
    UsageSnapshot  — periodic snapshot of employee/branch counts

Views (in billing/views.py) include the customer-facing subscription page,
plan comparison, and the SaaS super-admin revenue dashboard.
"""
from django.db import models

from core.models import TimeStampedModel


class Plan(TimeStampedModel):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    annual_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    employee_limit = models.PositiveIntegerField(default=10)
    branch_limit = models.PositiveIntegerField(default=1)
    is_premium_ai = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["monthly_price"]

    def __str__(self):
        return self.name


class Payment(TimeStampedModel):
    invoice = models.ForeignKey("tenants.Invoice", on_delete=models.CASCADE, related_name="payments")
    payment_ref = models.CharField(max_length=80, unique=True)
    paid_at = models.DateTimeField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, default="card")
    status = models.CharField(max_length=20, default="success")


class UsageSnapshot(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.CASCADE, related_name="usage_snapshots")
    employees_count = models.PositiveIntegerField(default=0)
    branches_count = models.PositiveIntegerField(default=0)
    payroll_processed_this_month = models.BooleanField(default=False)
    storage_used_mb = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
