from django.contrib import admin

from .models import AttendancePolicy, PunchRecord, Attendance, AttendanceRegularizationRequest


@admin.register(AttendancePolicy)
class AttendancePolicyAdmin(admin.ModelAdmin):
    list_display = ("tenant", "name", "late_grace_minutes", "full_day_hours", "is_default")


@admin.register(PunchRecord)
class PunchRecordAdmin(admin.ModelAdmin):
    list_display = ("employee", "punch_time", "punch_type", "source")
    list_filter = ("source", "punch_type")
    search_fields = ("employee__employee_code",)
    date_hierarchy = "punch_time"


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "status", "check_in", "check_out",
                    "worked_hours", "overtime_hours", "late_minutes")
    list_filter = ("status", "is_regularized")
    search_fields = ("employee__employee_code",)
    date_hierarchy = "date"


@admin.register(AttendanceRegularizationRequest)
class AttendanceRegularizationRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "requested_date", "status", "approved_by", "approved_at")
    list_filter = ("status",)
