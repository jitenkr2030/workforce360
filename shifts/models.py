"""Shift & roster management."""
from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager


class Shift(TenantOwnedModel):
    SHIFT_TYPE = [
        ("fixed", "Fixed"), ("rotational", "Rotational"),
        ("night", "Night"), ("flexible", "Flexible"),
        ("split", "Split"),
    ]
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20)
    shift_type = models.CharField(max_length=12, choices=SHIFT_TYPE, default="fixed")
    start_time = models.TimeField()
    end_time = models.TimeField()
    break_minutes = models.PositiveIntegerField(default=60)
    grace_late_minutes = models.PositiveIntegerField(default=15)
    is_night_shift = models.BooleanField(default=False)
    color = models.CharField(max_length=10, default="#198754")

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")
        ordering = ["name"]

    def __str__(self):
        return self.name


class ShiftAssignment(TenantOwnedModel):
    """Employee <-> Shift mapping (optionally date-bounded)."""
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="shift_assignments")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="assignments")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    weekly_off = models.CharField(max_length=40, default="sun,sat")  # CSV

    objects = TenantManager()

    class Meta:
        ordering = ["-effective_from"]

    def __str__(self):
        return f"{self.employee.employee_code} → {self.shift.name} ({self.effective_from})"


class Roster(TenantOwnedModel):
    """A weekly / monthly roster for a branch or department."""
    name = models.CharField(max_length=120)
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="rosters",
    )
    department = models.ForeignKey(
        "organization.Department", on_delete=models.SET_NULL, null=True, blank=True, related_name="rosters",
    )
    start_date = models.DateField()
    end_date = models.DateField()

    objects = TenantManager()

    def __str__(self):
        return f"{self.name} ({self.start_date}→{self.end_date})"


class RosterEntry(TenantOwnedModel):
    """A single day assignment inside a roster."""
    roster = models.ForeignKey(Roster, on_delete=models.CASCADE, related_name="entries")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="roster_entries")
    date = models.DateField()
    shift = models.ForeignKey(Shift, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    is_week_off = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "roster", "employee", "date")
        ordering = ["date"]
