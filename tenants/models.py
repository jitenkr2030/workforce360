"""
Tenants: Organization + Subscription + TenantSettings.

This is the SaaS root. One Organization == one tenant. Everything else
(employee, attendance, payroll, etc.) is owned by exactly one Organization.

The `Subscription` model tracks the active plan, employee / branch limits and
suspension state — checked at every request by `core.middleware.TenantMiddleware`.
"""
from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.managers import TenantManager

INDUSTRY_CHOICES = settings.WORKFORCE360["INDUSTRIES"]
PLAN_CHOICES = [(k, v["name"]) for k, v in settings.WORKFORCE360["PLANS"].items()]


class Organization(TimeStampedModel):
    """A single tenant — one customer organization."""

    name = models.CharField(max_length=160)
    slug = models.SlugField(unique=True, max_length=180)
    legal_name = models.CharField(max_length=200, blank=True)
    industry = models.CharField(max_length=40, choices=INDUSTRY_CHOICES, default="corporate")
    subdomain = models.SlugField(max_length=80, unique=True, blank=True, null=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    country = models.CharField(max_length=80, default="India")
    currency = models.CharField(max_length=8, default="INR")
    timezone = models.CharField(max_length=60, default="Asia/Kolkata")
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to="tenant_logos/", blank=True, null=True)

    # Configuration overrides (industry template + custom)
    config = models.JSONField(default=dict, blank=True)
    is_suspended = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    trial_ends_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Organization"
        verbose_name_plural = "Organizations"

    def __str__(self):
        return self.name

    @property
    def plan_code(self):
        sub = getattr(self, "subscription", None)
        return sub.plan_code if sub else None

    @property
    def employee_limit(self):
        sub = getattr(self, "subscription", None)
        return sub.employee_limit if sub else 0

    @property
    def branch_limit(self):
        sub = getattr(self, "subscription", None)
        return sub.branch_limit if sub else 0

    @property
    def active_module_codes(self):
        """Return the set of module codes this tenant has activated."""
        return set(self.config.get("active_modules", [])) or set()


class TenantSettings(TimeStampedModel):
    """Per-tenant configuration knobs that don't deserve their own model."""
    tenant = models.OneToOneField(
        Organization, on_delete=models.CASCADE, related_name="settings",
    )
    # Working week
    working_days = models.JSONField(default=list)  # e.g. ["mon","tue","wed","thu","fri"]
    weekly_off = models.CharField(max_length=20, default="sun,sat")
    work_start = models.TimeField(default="09:30")
    work_end = models.TimeField(default="18:30")
    full_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=8)
    half_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=4)
    late_grace_minutes = models.PositiveIntegerField(default=15)
    early_leave_grace_minutes = models.PositiveIntegerField(default=15)
    # Attendance
    enable_self_punch = models.BooleanField(default=True)
    enable_remote_punch = models.BooleanField(default=True)
    enable_qr_punch = models.BooleanField(default=False)
    # Leave
    default_casual_leave = models.PositiveIntegerField(default=12)
    default_sick_leave = models.PositiveIntegerField(default=12)
    default_earned_leave = models.PositiveIntegerField(default=15)
    # Payroll
    pf_applicable = models.BooleanField(default=True)
    esi_applicable = models.BooleanField(default=True)
    professional_tax_applicable = models.BooleanField(default=True)
    tds_applicable = models.BooleanField(default=True)
    # Notification channels
    notify_email = models.BooleanField(default=True)
    notify_sms = models.BooleanField(default=False)
    notify_whatsapp = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Tenant settings"
        verbose_name_plural = "Tenant settings"

    def __str__(self):
        return f"Settings — {self.tenant.name}"


class Subscription(TimeStampedModel):
    """Active subscription for a tenant. Exactly one row per tenant (latest)."""

    tenant = models.OneToOneField(
        Organization, on_delete=models.CASCADE, related_name="subscription",
    )
    plan_code = models.CharField(max_length=20, choices=PLAN_CHOICES, default="starter")
    billing_cycle = models.CharField(
        max_length=10, choices=[("monthly", "Monthly"), ("annual", "Annual")], default="monthly",
    )
    employee_limit = models.PositiveIntegerField(default=10)
    branch_limit = models.PositiveIntegerField(default=1)
    started_at = models.DateField()
    renews_at = models.DateField()
    is_active = models.BooleanField(default=True)
    additional_employee_licences = models.PositiveIntegerField(default=0)
    additional_branch_licences = models.PositiveIntegerField(default=0)
    monthly_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Subscription"
        verbose_name_plural = "Subscriptions"

    def __str__(self):
        return f"{self.tenant.name} — {self.get_plan_code_display()}"

    @property
    def effective_employee_limit(self):
        return self.employee_limit + self.additional_employee_licences

    @property
    def effective_branch_limit(self):
        return self.branch_limit + self.additional_branch_licences


class Invoice(TimeStampedModel):
    """SaaS-level invoice raised by the platform against a tenant."""

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("issued", "Issued"),
        ("paid", "Paid"),
        ("overdue", "Overdue"),
        ("cancelled", "Cancelled"),
    ]

    tenant = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="invoices")
    invoice_no = models.CharField(max_length=40, unique=True)
    issued_at = models.DateField()
    due_at = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="draft")
    gst_number = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)
    paid_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self):
        return f"{self.invoice_no} ({self.tenant.name})"


class Module(TimeStampedModel):
    """Catalogue of modules the tenant can activate."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    industry_defaults = models.JSONField(default=list, blank=True)
    is_premium = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class TenantModule(TimeStampedModel):
    """Activated module for a tenant (overrides the industry default)."""
    tenant = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="modules")
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="+")
    is_active = models.BooleanField(default=True)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = ("tenant", "module")
        verbose_name = "Tenant module"
        verbose_name_plural = "Tenant modules"

    def __str__(self):
        return f"{self.tenant.name} — {self.module.name}"


# Re-export for convenience imports elsewhere
__all__ = [
    "Organization", "TenantSettings", "Subscription", "Invoice",
    "Module", "TenantModule", "INDUSTRY_CHOICES", "PLAN_CHOICES",
]
