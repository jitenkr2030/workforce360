"""Contractor & outsourced workforce."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class Contractor(TenantOwnedModel):
    name = models.CharField(max_length=160)
    contact_person = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    gst = models.CharField(max_length=20, blank=True)
    pan = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()


class Contract(TenantOwnedModel):
    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name="contracts")
    title = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    billing_cycle = models.CharField(max_length=20, default="monthly")
    value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    document = models.FileField(upload_to="contractors/", blank=True, null=True)
    status = models.CharField(max_length=20, default="active")
    branches = models.ManyToManyField("organization.Branch", blank=True, related_name="contracts")

    objects = TenantManager()


class ContractEmployee(TenantOwnedModel):
    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name="workers")
    contract = models.ForeignKey(Contract, on_delete=models.SET_NULL, null=True, blank=True, related_name="workers")
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True)
    aadhaar = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    designation = models.CharField(max_length=80, blank=True)
    branch = models.ForeignKey("organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="contract_employees")
    deployed_at = models.DateField()
    released_at = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()


class ContractorInvoice(TenantOwnedModel):
    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name="invoices")
    contract = models.ForeignKey(Contract, on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices")
    invoice_number = models.CharField(max_length=40)
    invoice_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=20, default="pending")
    document = models.FileField(upload_to="contractor_invoices/", blank=True, null=True)

    objects = TenantManager()
