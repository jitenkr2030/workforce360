"""Notifications — internal + email/SMS/WhatsApp logs."""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Notification(TenantOwnedModel):
    recipient = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField()
    category = models.CharField(max_length=40, default="general")
    link = models.CharField(max_length=240, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read"])]


class EmailLog(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    recipient = models.EmailField()
    subject = models.CharField(max_length=240)
    body = models.TextField()
    status = models.CharField(max_length=20, default="queued")
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)


class SMSLog(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    recipient = models.CharField(max_length=20)
    body = models.CharField(max_length=240)
    status = models.CharField(max_length=20, default="queued")
    sent_at = models.DateTimeField(null=True, blank=True)


# --------------------------------------------------------------------------- #
# Notification dispatcher
# --------------------------------------------------------------------------- #
def notify_user(user, *, title, body, category="general", link=""):
    """Create an in-app Notification row."""
    tenant = getattr(user, "tenant", None)
    return Notification.objects.create(
        tenant=tenant, recipient=user, title=title, body=body,
        category=category, link=link,
    )


def notify_employee(employee, *, title, body, category="general", link=""):
    """Notify the user attached to an Employee, if any."""
    user = getattr(employee, "user", None)
    if user is None:
        return None
    return notify_user(user, title=title, body=body, category=category, link=link)
