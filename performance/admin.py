from django.contrib import admin
from .models import KPI, ReviewCycle, Review, Feedback


@admin.register(KPI)
class KPIAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "weight_percent")


@admin.register(ReviewCycle)
class ReviewCycleAdmin(admin.ModelAdmin):
    list_display = ("name", "cycle_type", "start_date", "end_date", "is_active")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("employee", "cycle", "reviewer", "status", "rating", "reviewed_at")
    list_filter = ("status",)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("review", "author", "is_peer", "created_at")
