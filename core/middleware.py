"""
Tenant & audit middleware.

TenantMiddleware:
    * Resolves the current organization from the user's profile.
    * Stalls inactive / suspended tenants.
    * Exposes `request.tenant` to views and templates.

AuditMiddleware:
    * Logs request metadata into the AuditLog table.
"""
import logging

from django.utils import timezone

logger = logging.getLogger(__name__)


class TenantMiddleware:
    """
    Attach `request.tenant` based on the authenticated user's employee record
    or their assigned organization. SaaS super-admins have no tenant.
    """

    EXEMPT_PREFIXES = (
        "/admin/",
        "/accounts/login/",
        "/accounts/logout/",
        "/static/",
        "/media/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        if hasattr(request, "user") and request.user.is_authenticated:
            # SaaS Super Admin has no tenant
            if not request.user.is_superuser:
                # Prefer an Employee profile; fall back to user.tenant FK if present
                tenant = None
                employee = getattr(request.user, "employee_profile", None)
                if employee is not None:
                    tenant = employee.tenant_id and employee.tenant
                elif getattr(request.user, "tenant_id", None):
                    tenant = request.user.tenant
                request.tenant = tenant

                # Tenant suspension gate (skip on billing pages so they can pay)
                if tenant and getattr(tenant, "is_suspended", False):
                    if not request.path.startswith("/billing/"):
                        from django.shortcuts import redirect
                        from django.contrib import messages
                        # Only flash once per session
                        if not request.session.get("suspend_notified"):
                            messages.error(
                                request,
                                "Your subscription is suspended. Please renew to continue.",
                            )
                            request.session["suspend_notified"] = True
                        return redirect("/billing/suspended/")

        response = self.get_response(request)
        return response


class AuditMiddleware:
    """Lightweight audit trail of authenticated requests."""

    EXEMPT_PREFIXES = ("/static/", "/media/", "/admin/jsi18n/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            if (
                hasattr(request, "user")
                and request.user.is_authenticated
                and not any(request.path.startswith(p) for p in self.EXEMPT_PREFIXES)
                and request.method in ("POST", "PUT", "PATCH", "DELETE")
            ):
                from core.models import AuditLog
                AuditLog.objects.create(
                    user=request.user,
                    tenant=request.tenant,
                    method=request.method,
                    path=request.path[:255],
                    status_code=response.status_code,
                    ip_address=self._client_ip(request),
                    timestamp=timezone.now(),
                )
        except Exception:  # noqa: BLE001
            logger.exception("Failed to write audit log entry")
        return response

    @staticmethod
    def _client_ip(request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR")
