from django.contrib import admin
from .models import Grievance, DisciplinaryCase, Investigation


@admin.register(Grievance)
class GrievanceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "priority", "status", "raised_at")
    list_filter = ("status", "priority", "category")


@admin.register(DisciplinaryCase)
class DisciplinaryCaseAdmin(admin.ModelAdmin):
    list_display = ("employee", "case_type", "title", "status", "opened_at")
    list_filter = ("case_type", "status")


@admin.register(Investigation)
class InvestigationAdmin(admin.ModelAdmin):
    list_display = ("case", "investigator", "started_at", "completed_at")
