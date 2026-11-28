from django.contrib import admin

from .models import LeaveType, LeaveBalance, LeaveApplication, LeaveEncashment


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "is_paid", "max_per_year", "encashable")
    list_filter = ("category", "is_paid", "encashable")


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "year", "opening", "accrued", "used", "available")
    list_filter = ("year",)
    search_fields = ("employee__employee_code",)


@admin.register(LeaveApplication)
class LeaveApplicationAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "from_date", "to_date", "days",
                    "status", "approved_by", "approved_at")
    list_filter = ("status", "leave_type")
    date_hierarchy = "from_date"
    search_fields = ("employee__employee_code",)


@admin.register(LeaveEncashment)
class LeaveEncashmentAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "days", "amount", "status")
    list_filter = ("status",)
