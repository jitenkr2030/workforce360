"""
Leave management.

Models:
    LeaveType            — casual, sick, earned, etc.
    LeaveBalance         — current balance per employee per year
    LeaveApplication     — request + multi-level approval
    LeaveEncashment      — request to encash unused leaves
    HolidayCalendar      — re-exported from organization for convenience
"""
from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager


class LeaveType(TenantOwnedModel):
    LEAVE_CATEGORIES = [
        ("paid", "Paid Leave"),
        ("unpaid", "Unpaid Leave"),
        ("special", "Special Leave"),
    ]

    name = models.CharField(max_length=60)
    code = models.CharField(max_length=20)
    category = models.CharField(max_length=10, choices=LEAVE_CATEGORIES, default="paid")
    is_paid = models.BooleanField(default=True)
    carry_forward = models.BooleanField(default=False)
    max_per_year = models.PositiveIntegerField(default=12)
    max_carry_forward = models.PositiveIntegerField(default=0)
    accrual_per_month = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    encashable = models.BooleanField(default=False)
    requires_document = models.BooleanField(default=False)
    applies_to_gender = models.CharField(max_length=2, blank=True, default="")  # m/f/o/""=all
    color = models.CharField(max_length=10, default="#0d6efd")

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")
        ordering = ["name"]

    def __str__(self):
        return self.name


class LeaveBalance(TenantOwnedModel):
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="leave_balances",
    )
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveIntegerField()
    opening = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    accrued = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    used = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    encashed = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    carry_forward_to_next = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "employee", "leave_type", "year")

    @property
    def available(self):
        return self.opening + self.accrued - self.used - self.encashed

    def __str__(self):
        return f"{self.employee.employee_code} {self.leave_type.code} {self.year}"


class LeaveApplication(TenantOwnedModel):
    STATUS = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
        ("auto_approved", "Auto Approved"),
    ]
    DURATION_UNIT = [("full", "Full Day"), ("half", "Half Day"), ("hours", "Hours")]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="leave_applications",
    )
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField(db_index=True)
    to_date = models.DateField(db_index=True)
    duration_unit = models.CharField(max_length=8, choices=DURATION_UNIT, default="full")
    days = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    reason = models.TextField()
    document = models.FileField(upload_to="leaves/", blank=True, null=True)
    status = models.CharField(max_length=14, choices=STATUS, default="pending", db_index=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approver_notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-applied_at"]

    def __str__(self):
        return f"{self.employee.employee_code} {self.leave_type.code} {self.from_date}→{self.to_date}"


class LeaveEncashment(TenantOwnedModel):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="encashments")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="+")
    days = models.DecimalField(max_digits=5, decimal_places=2)
    rate_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    objects = TenantManager()
