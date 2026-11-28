"""
Accounts: custom User model + Role.

The User model is intentionally lean — employee profile data lives in the
`employees` app, since contractors (no Django user) and aspirant candidates
need the same data without an authentication identity.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models

from core.models import TimeStampedModel


class Role(TimeStampedModel):
    """
    Pre-seeded role catalogue. Codes are referenced by `core.permissions` and
    by the `role_required` decorator — keep codes stable.
    """
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    is_system_role = models.BooleanField(default=True)
    is_staff_role = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]
        verbose_name = "Role"
        verbose_name_plural = "Roles"

    def __str__(self):
        return self.name


class User(AbstractUser):
    """
    Custom user. SaaS super-admins are still `is_superuser=True` and have no
    Role. Tenant users belong to exactly one Role within their organization.
    """
    role = models.ForeignKey(
        Role, on_delete=models.PROTECT, null=True, blank=True,
        related_name="users",
    )
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    # Optional link to tenant — used when a user is invited before they have an Employee record.
    tenant = models.ForeignKey(
        "tenants.Organization", on_delete=models.CASCADE,
        null=True, blank=True, related_name="users",
    )
    # Last visited URL (for nicer redirects after login)
    last_visited = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["username"]

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def is_hr(self):
        return self.role_id is not None and self.role.code in ("hr_admin", "hr_executive")

    @property
    def is_manager(self):
        return self.role_id is not None and self.role.code in (
            "department_head", "branch_manager", "reporting_manager", "project_manager",
        )

    @property
    def is_employee(self):
        return self.role_id is not None and self.role.code == "employee"


ROLES_TO_SEED = [
    ("super_admin",       "SaaS Super Admin",     "All platform tenants and subscriptions", True, True),
    ("owner",             "Organization Owner",   "Complete organization control",          True, True),
    ("director",          "Director / CEO",       "Organization-level dashboards",          True, True),
    ("hr_admin",          "HR Admin",             "Employee and HR operations",             True, True),
    ("hr_executive",      "HR Executive",         "Assigned HR functions",                  True, True),
    ("department_head",   "Department Head",      "Department employees and approvals",     True, True),
    ("branch_manager",    "Branch Manager",       "Branch operations",                      True, True),
    ("reporting_manager", "Reporting Manager",    "Direct reports and approvals",           True, True),
    ("finance_manager",   "Finance Manager",      "Payroll and expenses",                   True, True),
    ("accountant",        "Accountant",           "Financial transactions and reports",     True, True),
    ("office_admin",      "Office Admin",         "Facilities and assets",                  True, True),
    ("it_admin",          "IT Admin",             "Systems and equipment",                  True, True),
    ("project_manager",   "Project Manager",      "Projects and assigned workforce",        True, True),
    ("employee",          "Employee",             "Own employee portal",                    True, False),
    ("contractor",        "Contractor",           "Limited workforce portal",               True, False),
    ("auditor",           "Auditor",              "Authorized read-only access",            True, True),
]
