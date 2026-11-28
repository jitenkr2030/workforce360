from django.contrib import admin
from .models import ComplianceRule, ComplianceRecord, FilingReminder, LicenceRegistration


@admin.register(ComplianceRule)
class ComplianceRuleAdmin(admin.ModelAdmin):
    list_display = ("name", "jurisdiction", "category", "min_frequency_days")


@admin.register(ComplianceRecord)
class ComplianceRecordAdmin(admin.ModelAdmin):
    list_display = ("rule", "status", "last_checked", "next_due")
    list_filter = ("status",)


@admin.register(FilingReminder)
class FilingReminderAdmin(admin.ModelAdmin):
    list_display = ("reminder_date", "description", "completed")
    list_filter = ("completed",)


@admin.register(LicenceRegistration)
class LicenceRegistrationAdmin(admin.ModelAdmin):
    list_display = ("name", "licence_number", "expires_at")
