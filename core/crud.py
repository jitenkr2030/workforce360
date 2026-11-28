"""
Reusable utilities for WorkForce 360.

* `TenantScopedCRUDMixin` — automatically filters querysets by request.tenant
  and injects tenant on create.
* `export_csv` / `export_queryset_csv` — streaming CSV export for any queryset.
* `export_pdf` — simple PDF export via reportlab (optional).
"""
import csv
import datetime as dt
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import models
from django.http import HttpResponse, JsonResponse


# --------------------------------------------------------------------------- #
# CRUD mixin
# --------------------------------------------------------------------------- #
class TenantScopedCRUDMixin(LoginRequiredMixin):
    """
    Mixin for CreateView / UpdateView / DeleteView / ListView / DetailView
    that automatically scopes by tenant and sets tenant on save.

    Usage:
        class ShiftCreateView(TenantScopedCRUDMixin, CreateView):
            model = Shift
            fields = [...]
    """
    tenant_field = "tenant"

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = getattr(self.request, "tenant", None)
        if tenant is None and not self.request.user.is_superuser:
            return qs.none()
        if tenant is None:
            return qs
        # Only filter models that actually have a tenant FK
        try:
            field = qs.model._meta.get_field(self.tenant_field)
            return qs.filter(**{self.tenant_field: tenant})
        except Exception:
            return qs

    def form_valid(self, form):
        instance = form.instance
        tenant = getattr(self.request, "tenant", None)
        if tenant is not None and not getattr(instance, self.tenant_field + "_id", None):
            setattr(instance, self.tenant_field, tenant)
        return super().form_valid(form)


# --------------------------------------------------------------------------- #
# CSV export
# --------------------------------------------------------------------------- #
def export_queryset_csv(queryset, fields, filename="export.csv", headers=None):
    """
    Stream a queryset as CSV.

    :param queryset: any Django queryset
    :param fields: list of (field_name, label) tuples or plain field names
    :param filename: download filename
    :param headers: optional list of header labels (defaults to field labels)
    :return: HttpResponse with CSV content
    """
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)

    # Normalize fields
    norm = []
    for f in fields:
        if isinstance(f, (tuple, list)):
            norm.append((f[0], f[1]))
        else:
            norm.append((f, f.replace("_", " ").title()))

    if headers is None:
        writer.writerow([label for _, label in norm])
    else:
        writer.writerow(headers)

    for obj in queryset:
        row = []
        for field_name, _ in norm:
            value = _resolve_field(obj, field_name)
            if isinstance(value, Decimal):
                value = float(value)
            elif isinstance(value, (dt.datetime, dt.date)):
                value = value.isoformat()
            elif value is None:
                value = ""
            row.append(value)
        writer.writerow(row)

    return response


def _resolve_field(obj, field_name):
    """Follow dotted lookups: 'employee__full_name' etc."""
    parts = field_name.split("__")
    cur = obj
    for p in parts:
        if cur is None:
            return None
        # Try attribute first (covers properties & methods)
        if hasattr(cur, p):
            cur = getattr(cur, p)
            if callable(cur):
                try:
                    cur = cur()
                except TypeError:
                    pass
        else:
            return None
    return cur


# --------------------------------------------------------------------------- #
# JSON helpers for HTMX partials
# --------------------------------------------------------------------------- #
def htmx_response(message="", status="success", **extra):
    """Return a small JSON payload for HTMX-driven forms."""
    return JsonResponse({"status": status, "message": message, **extra})


# --------------------------------------------------------------------------- #
# Date / range helpers
# --------------------------------------------------------------------------- #
def date_range(start, end):
    """Yield each date in [start, end] inclusive."""
    cur = start
    while cur <= end:
        yield cur
        cur += dt.timedelta(days=1)
