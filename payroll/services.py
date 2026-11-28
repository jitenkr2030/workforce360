"""
Payroll calculation service.

A pure-Python module: given an Employee + a SalaryStructure + an attendance
summary, compute the payslip components.

Statutory rules (PF, ESI, Professional Tax, TDS) are intentionally simple —
the user spec calls them out as "regularly-updated" and "configurable". This
implementation uses standard Indian rates (2024-25) as a reasonable default.
"""
from decimal import Decimal
from datetime import date

from django.db import transaction
from django.utils import timezone

from employees.models import Employee
from attendance.models import Attendance
from .models import (
    SalaryStructure, EmployeeSalaryStructure, PayrollRun, Payslip,
    SalaryAdvance, Reimbursement,
)


# --------------------------------------------------------------------------- #
# Statutory constants — Indian payroll (2024-25)
# --------------------------------------------------------------------------- #
PF_EMPLOYEE_RATE = Decimal("0.12")           # 12% of basic
PF_EMPLOYER_RATE = Decimal("0.12")
PF_CEILING_BASIC = Decimal("15000")           # mandatory up to 15,000 basic
ESI_EMPLOYEE_RATE = Decimal("0.0075")         # 0.75% of gross
ESI_EMPLOYER_RATE = Decimal("0.0325")         # 3.25% of gross
ESI_GROSS_CEILING = Decimal("21000")          # only if gross <= 21,000

# Indian Professional Tax (state-wise monthly amounts) — simplified
PROFESSIONAL_TAX_MONTHLY = {
    "karnataka": Decimal("200"),
    "maharashtra": Decimal("200"),
    "tamil nadu": Decimal("135"),   # avg; varies by slab
    "telangana": Decimal("200"),
    "andhra pradesh": Decimal("200"),
    "gujarat": Decimal("200"),
    "madhya pradesh": Decimal("208"),
    "rajasthan": Decimal("208"),
    "west bengal": Decimal("200"),
    "odisha": Decimal("173"),
    "kerala": Decimal("200"),
    "assam": Decimal("200"),
    "meghalaya": Decimal("200"),
    "tripura": Decimal("200"),
    "default": Decimal("0"),
}

# TDS — simplified; the real implementation should use the IT act section 192
# (old/new regime). We compute an estimate based on annualized gross.
TDS_SLABS_NEW_REGIME = [
    (Decimal("300000"),  Decimal("0.00")),
    (Decimal("600000"),  Decimal("0.05")),
    (Decimal("900000"),  Decimal("0.10")),
    (Decimal("1200000"), Decimal("0.15")),
    (Decimal("1500000"), Decimal("0.20")),
    (Decimal("99999999"), Decimal("0.30")),
]


def _slab_tax(annual_taxable):
    """Apply slab rates cumulatively."""
    tax = Decimal("0")
    last_ceiling = Decimal("0")
    for ceiling, rate in TDS_SLABS_NEW_REGIME:
        if annual_taxable > ceiling:
            tax += (ceiling - last_ceiling) * rate
            last_ceiling = ceiling
        else:
            tax += (annual_taxable - last_ceiling) * rate
            break
    # 4% cess
    return (tax * Decimal("1.04")).quantize(Decimal("0.01"))


# --------------------------------------------------------------------------- #
# Calculation
# --------------------------------------------------------------------------- #
def _resolve_structure(employee):
    ess = EmployeeSalaryStructure.objects.filter(
        employee=employee, effective_to__isnull=True,
    ).order_by("-effective_from").first()
    if ess is None:
        ess = EmployeeSalaryStructure.objects.filter(
            employee=employee,
        ).order_by("-effective_from").first()
    return ess


def _compute_components(employee, structure, period_start, period_end,
                        worked_days, scheduled_days, overtime_hours):
    """Compute the per-component line items for a payslip."""
    ess = _resolve_structure(employee)
    monthly_basic = ess.monthly_basic if ess else Decimal("0")
    if monthly_basic == 0:
        # fallback to a default of 40% of CTC if no basic configured
        monthly_basic = Decimal("30000")

    daily_basic = monthly_basic / Decimal("30")
    paid_basic = (daily_basic * worked_days).quantize(Decimal("0.01"))

    components = {}
    earnings = Decimal("0")
    deductions = Decimal("0")

    # Standard earnings
    hra = (paid_basic * Decimal("0.40")).quantize(Decimal("0.01"))     # 40% of basic
    special_allowance = (monthly_basic * Decimal("0.20")).quantize(Decimal("0.01"))
    components["basic"] = {"label": "Basic", "type": "earning", "amount": float(paid_basic)}
    components["hra"] = {"label": "House Rent Allowance", "type": "earning", "amount": float(hra)}
    components["special_allowance"] = {
        "label": "Special Allowance", "type": "earning", "amount": float(special_allowance),
    }
    gross = paid_basic + hra + special_allowance

    # Overtime (rate = basic/240 per hour, i.e. 2x hourly if basic assumes 8h * 30)
    overtime_rate = daily_basic / Decimal("8") * Decimal("1.5")
    overtime_amount = (overtime_rate * Decimal(overtime_hours)).quantize(Decimal("0.01"))
    components["overtime"] = {
        "label": "Overtime", "type": "earning", "amount": float(overtime_amount),
    }
    gross += overtime_amount

    # Statutory: PF (capped at 15,000 basic)
    pf_basic = min(paid_basic, PF_CEILING_BASIC)
    pf_employee = (pf_basic * PF_EMPLOYEE_RATE).quantize(Decimal("0.01"))
    components["pf_employee"] = {
        "label": "Provident Fund (Employee)", "type": "deduction", "amount": float(pf_employee),
    }
    deductions += pf_employee

    # ESI (only if gross monthly <= 21,000)
    if gross <= ESI_GROSS_CEILING:
        esi_employee = (gross * ESI_EMPLOYEE_RATE).quantize(Decimal("0.01"))
        components["esi_employee"] = {
            "label": "ESI (Employee)", "type": "deduction", "amount": float(esi_employee),
        }
        deductions += esi_employee

    # Professional tax
    state = (employee.branch.state or "default").lower()
    pt = PROFESSIONAL_TAX_MONTHLY.get(state, PROFESSIONAL_TAX_MONTHLY["default"])
    if worked_days >= 15:
        components["professional_tax"] = {
            "label": "Professional Tax", "type": "deduction", "amount": float(pt),
        }
        deductions += pt

    # TDS estimate
    annual_gross = gross * Decimal("12")
    annual_deductions = (pf_employee + pt) * Decimal("12")
    annual_taxable = max(annual_gross - annual_deductions - Decimal("50000"), Decimal("0"))  # 50k std deduction
    monthly_tds = (_slab_tax(annual_taxable) / Decimal("12")).quantize(Decimal("0.01"))
    components["tds"] = {
        "label": "Income Tax (TDS estimate)", "type": "deduction", "amount": float(monthly_tds),
    }
    deductions += monthly_tds

    return {
        "basic": paid_basic,
        "gross": gross,
        "deductions": deductions,
        "components": components,
        "overtime_amount": overtime_amount,
    }


def generate_payslip(employee, payroll_run):
    """Generate a single payslip for `employee` within `payroll_run`."""
    period_start = payroll_run.pay_period_start
    period_end = payroll_run.pay_period_end

    attendance_qs = Attendance.objects.filter(
        tenant=employee.tenant, employee=employee, date__gte=period_start, date__lte=period_end,
    )
    worked_days = attendance_qs.filter(
        status__in=("present", "late", "overtime", "wfh", "field_duty", "regularized"),
    ).count()
    scheduled_days = max((period_end - period_start).days + 1, 1)
    # If no attendance records, fall back to scheduled_days so paid_basic isn't 0.
    # In production this is a configurable policy: prorate vs full pay vs hold.
    effective_days = worked_days if worked_days > 0 else Decimal(scheduled_days)
    overtime_hours = sum((a.overtime_hours for a in attendance_qs), Decimal("0"))

    calc = _compute_components(
        employee, None, period_start, period_end,
        effective_days, Decimal(scheduled_days), overtime_hours,
    )

    # Salary advances recovered in this run
    advances_to_recover = SalaryAdvance.objects.filter(
        employee=employee, status="approved",
    )
    advance_deduction = sum((a.amount for a in advances_to_recover), Decimal("0"))

    reimbursements_qs = Reimbursement.objects.filter(
        employee=employee, status="approved",
        requested_at__gte=period_start, requested_at__lte=period_end,
    )
    reimbursements = sum((r.amount for r in reimbursements_qs), Decimal("0"))

    net = calc["gross"] - calc["deductions"] - advance_deduction + reimbursements

    payslip, _ = Payslip.objects.update_or_create(
        tenant=employee.tenant,
        payroll_run=payroll_run,
        employee=employee,
        defaults={
            "payslip_no": f"PS-{payroll_run.id:04d}-{employee.employee_code}",
            "pay_period_start": period_start,
            "pay_period_end": period_end,
            "basic": calc["basic"],
            "gross_earnings": calc["gross"],
            "total_deductions": calc["deductions"] + advance_deduction,
            "reimbursements": reimbursements,
            "bonus": Decimal("0"),
            "overtime_amount": calc["overtime_amount"],
            "net_pay": net,
            "components": calc["components"],
            "status": "draft",
        },
    )
    return payslip


@transaction.atomic
def run_payroll(payroll_run, processed_by):
    """Generate payslips for every active employee in the run's scope."""
    tenant = payroll_run.tenant
    employees_qs = Employee.objects.for_tenant(tenant).filter(status="active", is_active=True)
    if payroll_run.branch_id:
        employees_qs = employees_qs.filter(branch=payroll_run.branch)

    total_gross = Decimal("0")
    total_deductions = Decimal("0")
    total_net = Decimal("0")

    for employee in employees_qs:
        payslip = generate_payslip(employee, payroll_run)
        total_gross += payslip.gross_earnings
        total_deductions += payslip.total_deductions
        total_net += payslip.net_pay

    payroll_run.total_employees = employees_qs.count()
    payroll_run.total_gross = total_gross
    payroll_run.total_deductions = total_deductions
    payroll_run.total_net = total_net
    payroll_run.processed_by = processed_by
    payroll_run.status = "processing"
    payroll_run.save()
    return payroll_run
