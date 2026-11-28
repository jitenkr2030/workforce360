from django.contrib import admin

from .models import (
    Organization, TenantSettings, Subscription, Invoice, Module, TenantModule,
)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "plan_code", "is_active", "is_suspended", "trial_ends_at", "created_at")
    list_filter = ("industry", "is_active", "is_suspended")
    search_fields = ("name", "legal_name", "contact_email", "subdomain")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ()


@admin.register(TenantSettings)
class TenantSettingsAdmin(admin.ModelAdmin):
    list_display = ("tenant", "work_start", "work_end", "pf_applicable", "esi_applicable")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("tenant", "plan_code", "billing_cycle", "employee_limit",
                    "renews_at", "is_active", "monthly_revenue")
    list_filter = ("plan_code", "billing_cycle", "is_active")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_no", "tenant", "issued_at", "due_at", "total", "status")
    list_filter = ("status",)
    search_fields = ("invoice_no", "tenant__name")


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_premium", "is_active")
    list_filter = ("is_premium", "is_active")
    prepopulated_fields = {"code": ("name",)}


@admin.register(TenantModule)
class TenantModuleAdmin(admin.ModelAdmin):
    list_display = ("tenant", "module", "is_active")
    list_filter = ("is_active",)
