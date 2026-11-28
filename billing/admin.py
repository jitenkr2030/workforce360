from django.contrib import admin
from .models import Plan, Payment, UsageSnapshot


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "monthly_price", "annual_price",
                    "employee_limit", "branch_limit", "is_premium_ai", "is_active")
    list_filter = ("is_active", "is_premium_ai")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("payment_ref", "invoice", "amount", "method", "status", "paid_at")
    list_filter = ("status", "method")


@admin.register(UsageSnapshot)
class UsageSnapshotAdmin(admin.ModelAdmin):
    list_display = ("tenant", "employees_count", "branches_count", "created_at")
