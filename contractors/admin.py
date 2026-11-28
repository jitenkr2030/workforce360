from django.contrib import admin
from .models import Contractor, Contract, ContractEmployee, ContractorInvoice


@admin.register(Contractor)
class ContractorAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "phone", "is_active")
    list_filter = ("is_active",)


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("title", "contractor", "start_date", "end_date", "value", "status")
    list_filter = ("status",)


@admin.register(ContractEmployee)
class ContractEmployeeAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "contractor", "designation", "deployed_at", "is_active")
    list_filter = ("is_active",)


@admin.register(ContractorInvoice)
class ContractorInvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "contractor", "invoice_date", "amount", "status")
    list_filter = ("status",)
