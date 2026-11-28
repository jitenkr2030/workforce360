from django.contrib import admin
from .models import Job, Candidate, JobApplication, Interview


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "department", "openings", "status", "posted_at")
    list_filter = ("status",)
    date_hierarchy = "posted_at"


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "experience_years", "current_employer")
    search_fields = ("first_name", "last_name", "email")


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("candidate", "job", "status", "applied_at")
    list_filter = ("status",)


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ("application", "round", "title", "interviewer", "scheduled_at", "status")
    list_filter = ("status",)
