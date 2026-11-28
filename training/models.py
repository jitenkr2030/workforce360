"""Training & development."""
from django.db import models
from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Course(TenantOwnedModel):
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    duration_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    instructor = models.CharField(max_length=160, blank=True)
    is_online = models.BooleanField(default=False)
    url = models.URLField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]


class TrainingSession(TenantOwnedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sessions")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=160, blank=True)
    capacity = models.PositiveIntegerField(default=20)
    enrolled_count = models.PositiveIntegerField(default=0)

    objects = TenantManager()


class TrainingEnrollment(TenantOwnedModel):
    STATUS = [("enrolled", "Enrolled"), ("attended", "Attended"),
              ("completed", "Completed"), ("dropped", "Dropped")]
    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name="enrollments")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="trainings")
    status = models.CharField(max_length=12, choices=STATUS, default="enrolled")
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    certified_at = models.DateField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "session", "employee")
