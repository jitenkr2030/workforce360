"""Expense & reimbursement management."""
from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager


class ExpenseCategory(TenantOwnedModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    default_budget_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")


class ExpenseClaim(TenantOwnedModel):
    STATUS = [
        ("draft", "Draft"), ("submitted", "Submitted"),
        ("approved", "Approved"), ("rejected", "Rejected"),
        ("paid", "Paid"), ("cancelled", "Cancelled"),
    ]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="expense_claims")
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="claims")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    incurred_date = models.DateField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    receipt = models.FileField(upload_to="expenses/", blank=True, null=True)
    status = models.CharField(max_length=12, choices=STATUS, default="draft", db_index=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="expense_claims",
    )
    project = models.ForeignKey(
        "tasks.Project", on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["-submitted_at"]


class BudgetAllocation(TenantOwnedModel):
    department = models.ForeignKey(
        "organization.Department", on_delete=models.CASCADE, null=True, blank=True, related_name="budgets",
    )
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.CASCADE, null=True, blank=True, related_name="budgets",
    )
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="+")
    month = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    objects = TenantManager()
