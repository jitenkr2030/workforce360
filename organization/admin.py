from django.contrib import admin

from .models import Company, Branch, Department, Designation, CostCentre, HolidayCalendar


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "pan", "gst", "is_head_office", "is_active")
    list_filter = ("is_head_office", "is_active")
    search_fields = ("name", "legal_name", "pan", "gst")


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "city", "is_headquarters", "is_active")
    list_filter = ("is_headquarters", "is_active", "city")
    search_fields = ("name", "code", "city")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "branch", "head", "is_active")
    list_filter = ("is_active", "branch")
    search_fields = ("name", "code")
    autocomplete_fields = ("branch", "head", "parent")


@admin.register(Designation)
class DesignationAdmin(admin.ModelAdmin):
    list_display = ("name", "grade", "reports_to")
    search_fields = ("name", "code", "grade")
    autocomplete_fields = ("reports_to",)


@admin.register(CostCentre)
class CostCentreAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")


@admin.register(HolidayCalendar)
class HolidayCalendarAdmin(admin.ModelAdmin):
    list_display = ("name", "date", "branch", "is_optional", "is_restricted")
    list_filter = ("is_optional", "is_restricted", "branch")
    search_fields = ("name",)
