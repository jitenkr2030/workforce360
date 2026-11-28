"""Document & contract management."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class DocumentTemplate(TenantOwnedModel):
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=40)
    description = models.TextField(blank=True)
    template_body = models.TextField()
    applicable_to_employee_types = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")


class GeneratedDocument(TenantOwnedModel):
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="generated_documents")
    template = models.ForeignKey(DocumentTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    name = models.CharField(max_length=160)
    file = models.FileField(upload_to="documents/", blank=True, null=True)
    body = models.TextField(blank=True)
    generated_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    generated_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    objects = TenantManager()

    class Meta:
        ordering = ["-generated_at"]


class DocumentExpiry(TenantOwnedModel):
    document = models.ForeignKey(GeneratedDocument, on_delete=models.CASCADE, related_name="expiries")
    expires_at = models.DateField()
    reminded = models.BooleanField(default=False)

    objects = TenantManager()
