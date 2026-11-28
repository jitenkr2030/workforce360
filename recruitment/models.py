"""Recruitment & onboarding."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class Job(TenantOwnedModel):
    STATUS = [("open", "Open"), ("on_hold", "On Hold"), ("closed", "Closed")]
    title = models.CharField(max_length=200)
    department = models.ForeignKey("organization.Department", on_delete=models.SET_NULL, null=True, blank=True, related_name="jobs")
    designation = models.ForeignKey("organization.Designation", on_delete=models.SET_NULL, null=True, blank=True, related_name="jobs")
    branch = models.ForeignKey("organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="jobs")
    description = models.TextField()
    requirements = models.TextField(blank=True)
    openings = models.PositiveIntegerField(default=1)
    experience_years_min = models.PositiveIntegerField(default=0)
    experience_years_max = models.PositiveIntegerField(default=10)
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    posted_at = models.DateTimeField(auto_now_add=True)
    closing_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="open", db_index=True)
    is_public = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-posted_at"]


class Candidate(TenantOwnedModel):
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    resume = models.FileField(upload_to="recruitment/resumes/", blank=True, null=True)
    experience_years = models.PositiveIntegerField(default=0)
    current_employer = models.CharField(max_length=160, blank=True)
    current_ctc = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expected_ctc = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notice_period_days = models.PositiveIntegerField(default=30)
    skills = models.TextField(blank=True)
    source = models.CharField(max_length=80, blank=True)

    objects = TenantManager()


class JobApplication(TenantOwnedModel):
    STATUS = [
        ("applied", "Applied"), ("screening", "Screening"),
        ("interview", "Interview"), ("offer", "Offer"),
        ("hired", "Hired"), ("rejected", "Rejected"), ("withdrawn", "Withdrawn"),
    ]
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="applications")
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=STATUS, default="applied", db_index=True)
    rating = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "job", "candidate")


class Interview(TenantOwnedModel):
    application = models.ForeignKey(JobApplication, on_delete=models.CASCADE, related_name="interviews")
    round = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=160)
    interviewer = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="interviews_conducted")
    scheduled_at = models.DateTimeField(null=True, blank=True)
    mode = models.CharField(max_length=20, default="in_person")
    location = models.CharField(max_length=160, blank=True)
    feedback = models.TextField(blank=True)
    rating = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, default="scheduled")

    objects = TenantManager()
