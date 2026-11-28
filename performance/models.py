"""Performance management."""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class KPI(TenantOwnedModel):
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    target = models.CharField(max_length=160)
    weight_percent = models.PositiveIntegerField(default=10)
    department = models.ForeignKey(
        "organization.Department", on_delete=models.SET_NULL, null=True, blank=True, related_name="kpis",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ReviewCycle(TenantOwnedModel):
    name = models.CharField(max_length=120)
    cycle_type = models.CharField(max_length=20, default="annual")
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    objects = TenantManager()


class Review(TenantOwnedModel):
    STATUS = [
        ("draft", "Draft"), ("self_assessment", "Self Assessment"),
        ("manager_review", "Manager Review"), ("completed", "Completed"),
        ("acknowledged", "Acknowledged"),
    ]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="reviews")
    cycle = models.ForeignKey(ReviewCycle, on_delete=models.PROTECT, related_name="reviews")
    reviewer = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="conducted_reviews",
    )
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    rating = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    self_assessment = models.TextField(blank=True)
    manager_assessment = models.TextField(blank=True)
    improvement_plan = models.TextField(blank=True)
    promotion_recommendation = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-cycle__start_date"]
        unique_together = ("tenant", "employee", "cycle")


class Feedback(TimeStampedModel):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="feedbacks")
    author = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    body = models.TextField()
    is_peer = models.BooleanField(default=False)
