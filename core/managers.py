"""
Tenant-aware querysets and a custom manager.

Any manager attached to a TenantOwnedModel should be TenantManager, so callers
can do `Model.objects.for_tenant(org)` and never accidentally read another
tenant's data.
"""
from django.db import models


class TenantQuerySet(models.QuerySet):
    def for_tenant(self, tenant):
        if tenant is None:
            return self.none()
        return self.filter(tenant=tenant)

    def active(self):
        return self.filter(is_active=True)


class TenantManager(models.Manager.from_queryset(TenantQuerySet)):
    """Default manager for TenantOwnedModel subclasses."""

    def get_queryset(self):
        return super().get_queryset()

    def for_tenant(self, tenant):
        return self.get_queryset().for_tenant(tenant)

    def active(self):
        return self.get_queryset().active()
