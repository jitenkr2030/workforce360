"""
Role-based access control helpers.

* `role_required(code)` — decorator, restricts a view to one or more role codes.
* `TenantPermission` — DRF permission with the same rule.
* `can(user, action, scope)` — generic, configurable action check.
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from rest_framework import permissions


def _user_role_code(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return "super_admin"
    role = getattr(user, "role", None)
    return role.code if role else None


def role_required(*role_codes):
    """Restrict a Django view to one or more role codes. Super-admins bypass."""
    codes = set(role_codes)

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            code = _user_role_code(request.user)
            if code == "super_admin" or code in codes:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("Your role does not have access to this page.")

        return _wrapped

    return decorator


class TenantPermission(permissions.BasePermission):
    """DRF permission: authenticated + role must match."""

    required_roles: tuple = ()

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        code = _user_role_code(request.user)
        if not self.required_roles:
            return True
        return code in self.required_roles

    def has_object_permission(self, request, view, obj):
        # Cross-tenant reads blocked
        tenant = getattr(request, "tenant", None)
        if tenant is None and not request.user.is_superuser:
            return False
        obj_tenant = getattr(obj, "tenant", None)
        if obj_tenant is None:
            return True
        return obj_tenant == tenant or request.user.is_superuser


# --------------------------------------------------------------------------- #
# Action matrix
# --------------------------------------------------------------------------- #
# A simple permission matrix, configurable from the database (RolePermission).
# Falls back to these defaults when no RolePermission rows are seeded.
ACTION_MATRIX = {
    "owner":             {"*": True},
    "director":          {"view_dashboard": True, "view_reports": True, "approve_workflow": True},
    "hr_admin":          {"manage_employees": True, "manage_payroll": True, "manage_attendance": True,
                          "approve_workflow": True, "view_reports": True, "manage_recruitment": True,
                          "manage_compliance": True},
    "hr_executive":      {"manage_employees": True, "manage_attendance": True, "view_reports": True,
                          "manage_recruitment": True},
    "department_head":   {"view_team": True, "approve_workflow": True, "assign_tasks": True,
                          "view_reports": True},
    "branch_manager":    {"view_branch": True, "approve_workflow": True, "view_reports": True},
    "reporting_manager": {"view_team": True, "approve_workflow": True, "assign_tasks": True},
    "finance_manager":   {"manage_payroll": True, "manage_expenses": True, "view_reports": True,
                          "approve_workflow": True},
    "accountant":        {"manage_payroll": True, "view_reports": True},
    "office_admin":      {"manage_assets": True, "manage_visitors": True, "manage_facilities": True},
    "it_admin":          {"manage_assets": True, "manage_users": True},
    "project_manager":   {"manage_projects": True, "assign_tasks": True, "view_reports": True},
    "employee":          {"self_service": True},
    "contractor":        {"self_service": True, "view_assigned_workforce": True},
    "auditor":           {"view_reports": True},
}


def can(user, action):
    """Check whether `user` is allowed to perform `action`."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    code = _user_role_code(user)
    if code is None:
        return False
    role_perms = ACTION_MATRIX.get(code, {})
    return role_perms.get("*", False) or role_perms.get(action, False)
