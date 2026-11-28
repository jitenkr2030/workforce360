# Core infrastructure for WorkForce 360
# Shared base models, tenant middleware, RBAC helpers, audit log.
from django.apps import apps
from django.conf import settings
from django.db import models
from django.contrib.auth import get_user_model


class TimeStampedModel(models.Model):
    """Add created_at / updated_at to every model."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class TenantOwnedModel(TimeStampedModel):
    """
    Every organization-owned record is tenant-scoped.

    Cross-organization access is prevented by the TenantMiddleware and the
    TenantQuerySet below.
    """
    tenant = models.ForeignKey(
        "tenants.Organization",
        on_delete=models.CASCADE,
        related_name="+",
        editable=False,
        db_index=True,
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        # If a user is creating this from a request, tenant should already be set.
        if not self.tenant_id:
            raise ValueError("TenantOwnedModel requires a tenant")
        super().save(*args, **kwargs)


class SoftDeleteModel(models.Model):
    """Soft-delete mixin used for Employee, Contractor, etc."""
    is_active = models.BooleanField(default=True, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        from django.utils import timezone
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save()


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def get_app_models():
    """Yield (app_label, model_name) for every installed model."""
    for model in apps.get_models():
        yield model


def is_tenant_owned(model):
    """Return True if `model` subclasses TenantOwnedModel."""
    from core.models import TenantOwnedModel
    return issubclass(model, TenantOwnedModel)


# --------------------------------------------------------------------------- #
# Audit log
# --------------------------------------------------------------------------- #
class AuditLog(models.Model):
    """
    Append-only audit trail of mutating requests. Read by the SaaS Super Admin
    dashboard and the Compliance module.
    """
    user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="audit_entries",
    )
    tenant = models.ForeignKey(
        "tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="audit_entries",
    )
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=255)
    status_code = models.IntegerField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Audit log entry"
        verbose_name_plural = "Audit log"

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M} {self.method} {self.path} ({self.status_code})"
