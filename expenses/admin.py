from django.contrib import admin
from .models import ExpenseCategory, ExpenseClaim, BudgetAllocation


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "default_budget_monthly")


@admin.register(ExpenseClaim)
class ExpenseClaimAdmin(admin.ModelAdmin):
    list_display = ("employee", "category", "amount", "incurred_date", "status", "approved_at")
    list_filter = ("status", "category")
    date_hierarchy = "incurred_date"


@admin.register(BudgetAllocation)
class BudgetAllocationAdmin(admin.ModelAdmin):
    list_display = ("department", "branch", "category", "month", "amount")
