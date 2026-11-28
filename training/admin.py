from django.contrib import admin
from .models import Course, TrainingSession, TrainingEnrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_hours", "is_online")


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ("course", "start_date", "end_date", "enrolled_count", "capacity")


@admin.register(TrainingEnrollment)
class TrainingEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("employee", "session", "status", "score", "certified_at")
    list_filter = ("status",)
