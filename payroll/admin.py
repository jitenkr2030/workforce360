from django.contrib import admin

from .models import (
    SalaryComponent, SalaryStructure, StructureComponent,
    EmployeeSalaryStructure, PayrollRun, Payslip,
    SalaryAdvance, Reimbursement,
)


class StructureComponentInline(admin.TabularInline):
    model = StructureComponent
    extra = 0


@admin.register(SalaryComponent)
class SalaryComponentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "component_type", "calc_type", "rate",
                    "is_statutory", "is_active")
    list_filter = ("component_type", "is_statutory", "is_active")


@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "is_default", "is_active")
    list_filter = ("is_default", "is_active")
    search_fields = ("name",)
    inlines = [StructureComponentInline]


@admin.register(EmployeeSalaryStructure)
class EmployeeSalaryStructureAdmin(admin.ModelAdmin):
    list_display = ("employee", "structure", "monthly_basic", "effective_from", "effective_to")
    autocomplete_fields = ("employee", "structure")


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "branch", "pay_period_start", "pay_period_end",
                    "status", "total_employees", "total_net")
    list_filter = ("status",)
    date_hierarchy = "pay_period_start"


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = ("payslip_no", "employee", "pay_period_end", "gross_earnings",
                    "total_deductions", "net_pay", "status")
    list_filter = ("status",)
    search_fields = ("payslip_no", "employee__employee_code")
    date_hierarchy = "pay_period_end"


@admin.register(SalaryAdvance)
class SalaryAdvanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "amount", "requested_for_month", "status")
    list_filter = ("status",)


@admin.register(Reimbursement)
class ReimbursementAdmin(admin.ModelAdmin):
    list_display = ("employee", "amount", "requested_at", "status")
    list_filter = ("status",)
