from django.contrib import admin

from .models import (
    Employee, EmploymentHistory, EmployeeDocument,
    Skill, EmployeeSkill, Education, PreviousEmployment,
)


class EmploymentHistoryInline(admin.TabularInline):
    model = EmploymentHistory
    extra = 0


class EmployeeDocumentInline(admin.TabularInline):
    model = EmployeeDocument
    extra = 0
    readonly_fields = ("uploaded_at",)


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_code", "full_name", "department", "designation",
                    "branch", "status", "joining_date")
    list_filter = ("status", "employee_type", "branch", "department")
    search_fields = ("employee_code", "first_name", "last_name", "work_email",
                     "personal_email", "phone", "pan")
    autocomplete_fields = ("user", "company", "branch", "department",
                           "designation", "reporting_manager", "cost_centre")
    inlines = [EmploymentHistoryInline, EmployeeDocumentInline, EducationInline]
    date_hierarchy = "joining_date"


@admin.register(EmploymentHistory)
class EmploymentHistoryAdmin(admin.ModelAdmin):
    list_display = ("employee", "event_type", "effective_date", "from_value", "to_value")
    list_filter = ("event_type",)
    search_fields = ("employee__employee_code", "employee__first_name")


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = ("employee", "name", "document_type", "uploaded_at", "expiry_date")
    list_filter = ("document_type",)
    search_fields = ("name", "employee__employee_code")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "tenant")
    list_filter = ("category",)
    search_fields = ("name", "category")


@admin.register(EmployeeSkill)
class EmployeeSkillAdmin(admin.ModelAdmin):
    list_display = ("employee", "skill", "proficiency", "certified")
    list_filter = ("proficiency", "certified")
    autocomplete_fields = ("employee", "skill")


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("employee", "degree", "institution", "year_of_passing")


@admin.register(PreviousEmployment)
class PreviousEmploymentAdmin(admin.ModelAdmin):
    list_display = ("employee", "employer", "designation", "from_date", "to_date")
