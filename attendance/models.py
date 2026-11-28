"""
Attendance & time management.

Models:
    AttendancePolicy   — per-tenant rules
    PunchRecord        — every check-in/out (raw)
    Attendance         — daily summary record
    AttendanceRegularizationRequest — manager-approved corrections
"""
from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager


class AttendancePolicy(TenantOwnedModel):
    """Per-tenant attendance rules. Falls back to TenantSettings if absent."""
    name = models.CharField(max_length=80, default="Default")
    late_grace_minutes = models.PositiveIntegerField(default=15)
    early_leave_grace_minutes = models.PositiveIntegerField(default=15)
    half_day_threshold_hours = models.DecimalField(max_digits=4, decimal_places=2, default=4)
    full_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=8)
    overtime_threshold_hours = models.DecimalField(max_digits=4, decimal_places=2, default=9)
    enable_auto_regularization = models.BooleanField(default=False)
    is_default = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        verbose_name = "Attendance policy"
        verbose_name_plural = "Attendance policies"

    def __str__(self):
        return f"{self.tenant.name} — {self.name}"


class PunchRecord(TenantOwnedModel):
    """Raw punch — single check-in or check-out."""
    PUNCH_TYPE = [("in", "Check-In"), ("out", "Check-Out")]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="punches",
    )
    punch_time = models.DateTimeField(db_index=True)
    punch_type = models.CharField(max_length=4, choices=PUNCH_TYPE)
    source = models.CharField(
        max_length=20,
        choices=[
            ("web", "Web"), ("mobile", "Mobile"), ("biometric", "Biometric"),
            ("qr", "QR Code"), ("gps", "GPS"), ("manual", "Manual"),
        ],
        default="web",
    )
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    notes = models.CharField(max_length=200, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-punch_time"]
        indexes = [models.Index(fields=["employee", "punch_time"])]

    def __str__(self):
        return f"{self.employee.employee_code} {self.punch_type} {self.punch_time}"


class Attendance(TenantOwnedModel):
    """Daily summary derived from PunchRecord. The single source of truth for reports."""

    STATUS_CHOICES = [
        ("present", "Present"),
        ("absent", "Absent"),
        ("late", "Late Arrival"),
        ("half_day", "Half Day"),
        ("early_leave", "Early Departure"),
        ("week_off", "Week Off"),
        ("holiday", "Holiday"),
        ("leave", "On Leave"),
        ("wfh", "Work From Home"),
        ("field_duty", "Field Duty"),
        ("overtime", "Overtime"),
        ("regularized", "Regularized"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="attendance_records",
    )
    date = models.DateField(db_index=True)
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    worked_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    late_minutes = models.PositiveIntegerField(default=0)
    early_leave_minutes = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="present")
    notes = models.CharField(max_length=200, blank=True)
    is_regularized = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "employee", "date")
        ordering = ["-date"]
        indexes = [
            models.Index(fields=["employee", "date"]),
            models.Index(fields=["date", "status"]),
        ]

    def __str__(self):
        return f"{self.employee.employee_code} {self.date} {self.status}"


class AttendanceRegularizationRequest(TenantOwnedModel):
    """Employee requests correction; manager approves."""
    STATUS = [
        ("pending", "Pending"), ("approved", "Approved"),
        ("rejected", "Rejected"), ("cancelled", "Cancelled"),
    ]
    attendance = models.ForeignKey(
        Attendance, on_delete=models.CASCADE, related_name="regularization_requests",
        null=True, blank=True,
    )
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="regularization_requests",
    )
    requested_date = models.DateField()
    requested_check_in = models.DateTimeField(null=True, blank=True)
    requested_check_out = models.DateTimeField(null=True, blank=True)
    reason = models.TextField()
    status = models.CharField(max_length=12, choices=STATUS, default="pending", db_index=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approver_notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-requested_date"]
