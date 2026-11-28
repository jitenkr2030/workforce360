"""Context processors expose tenant + role data to every template."""
from django.conf import settings


def tenant_context(request):
    """Expose the active organization so every template can show its name."""
    tenant = getattr(request, "tenant", None)
    ctx = {
        "current_tenant": tenant,
        "wf360_settings": getattr(settings, "WORKFORCE360", {}),
    }
    if tenant is not None:
        ctx.update(
            {
                "tenant_name": tenant.name,
                "tenant_industry": tenant.get_industry_display(),
                "tenant_plan": getattr(tenant, "plan_code", None),
            }
        )
    return ctx


def role_context(request):
    """Surface the user's effective role for sidebar highlighting."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"user_role": None, "user_role_label": None}

    role = getattr(user, "role", None)
    if role is not None:
        return {
            "user_role": role.code,
            "user_role_label": role.name,
            "user_role_is_staff": role.is_staff_role,
            "user_role_is_hr": role.code in ("hr_admin", "hr_executive"),
            "user_role_is_manager": role.code in ("department_head", "branch_manager", "reporting_manager", "project_manager"),
            "user_role_is_finance": role.code in ("finance_manager", "accountant"),
            "user_role_is_employee": role.code == "employee",
            "user_role_is_owner": role.code == "owner",
            "user_role_is_super_admin": user.is_superuser,
        }
    return {"user_role": None, "user_role_label": None}
