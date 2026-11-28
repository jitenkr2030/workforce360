"""
Payroll & compensation.

Models:
    SalaryComponent   — earning or deduction component (basic, HRA, PF, etc.)
    SalaryStructure  — template with component percentages
    EmployeeSalaryStructure — assignment of structure to employee with overrides
    PayrollRun        — monthly batch for a tenant / branch
    Payslip           — generated per employee per run
"""
from decimal import Decimal

from django.db import models

from core.models import TenantOwnedModel
from core.managers import TenantManager

COMPONENT_TYPES = [
    ("earning", "Earning"),
    ("deduction", "Deduction"),
    ("reimbursement", "Reimbursement"),
    ("bonus", "Bonus"),
    ("statutory", "Statutory"),
]
CALC_TYPES = [
    ("fixed", "Fixed Amount"),
    ("percentage_of_basic", "Percentage of Basic"),
    ("percentage_of_gross", "Percentage of Gross"),
    ("formula", "Formula"),
    ("manual", "Manual"),
]


class SalaryComponent(TenantOwnedModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20)
    component_type = models.CharField(max_length=14, choices=COMPONENT_TYPES, default="earning")
    calc_type = models.CharField(max_length=20, choices=CALC_TYPES, default="percentage_of_basic")
    rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_taxable = models.BooleanField(default=True)
    is_statutory = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "code")
        ordering = ["component_type", "name"]

    def __str__(self):
        return self.name


class SalaryStructure(TenantOwnedModel):
    name = models.CharField(max_length=80)
    is_default = models.BooleanField(default=False)
    components = models.ManyToManyField(SalaryComponent, through="StructureComponent")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class StructureComponent(models.Model):
    structure = models.ForeignKey(SalaryStructure, on_delete=models.CASCADE, related_name="structure_components")
    component = models.ForeignKey(SalaryComponent, on_delete=models.CASCADE, related_name="+")
    order = models.PositiveIntegerField(default=0)
    override_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["order"]
        unique_together = ("structure", "component")


class EmployeeSalaryStructure(TenantOwnedModel):
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="salary_structures")
    structure = models.ForeignKey(SalaryStructure, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    monthly_basic = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # Quick overrides — keeps payroll calculation independent of structure history
    overrides = models.JSONField(default=dict, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-effective_from"]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.structure.name}"


class PayrollRun(TenantOwnedModel):
    STATUS = [
        ("draft", "Draft"), ("processing", "Processing"),
        ("approved", "Approved"), ("paid", "Paid"),
        ("cancelled", "Cancelled"),
    ]
    name = models.CharField(max_length=120)
    pay_period_start = models.DateField()
    pay_period_end = models.DateField()
    pay_date = models.DateField()
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="payroll_runs",
    )
    status = models.CharField(max_length=12, choices=STATUS, default="draft", db_index=True)
    processed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    total_employees = models.PositiveIntegerField(default=0)
    total_gross = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_net = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    objects = TenantManager()

    class Meta:
        ordering = ["-pay_period_start"]
        unique_together = ("tenant", "name")

    def __str__(self):
        return f"{self.name} ({self.status})"


class Payslip(TenantOwnedModel):
    STATUS = [
        ("draft", "Draft"), ("approved", "Approved"),
        ("paid", "Paid"), ("cancelled", "Cancelled"), ("held", "Held"),
    ]
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="payslips")
    payslip_no = models.CharField(max_length=40, unique=True)
    pay_period_start = models.DateField()
    pay_period_end = models.DateField()
    basic = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gross_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reimbursements = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    overtime_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_pay = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=12, choices=STATUS, default="draft", db_index=True)
    components = models.JSONField(default=dict, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "payslip_no")
        ordering = ["-pay_period_end"]

    def __str__(self):
        return f"{self.payslip_no} ({self.employee.employee_code})"


class SalaryAdvance(TenantOwnedModel):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"),
              ("disbursed", "Disbursed"), ("recovered", "Recovered")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="advances")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    requested_at = models.DateField(auto_now_add=True)
    requested_for_month = models.DateField()
    reason = models.TextField(blank=True)
    repayment_installments = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=12, choices=STATUS, default="pending")
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    objects = TenantManager()


class Reimbursement(TenantOwnedModel):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"),
              ("paid", "Paid")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="reimbursements")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    requested_at = models.DateField(auto_now_add=True)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="pending")
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    objects = TenantManager()
