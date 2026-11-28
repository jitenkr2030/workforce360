"""
Rule-based AI HR assistant.

Since we don't have an LLM wired in production, this module ships a deterministic
rule-based assistant that answers common policy questions, detects attendance
anomalies, generates natural-language summaries of reports, and recommends
workflows. Swap the `answer_question` function for an LLM call to upgrade to
true NLP.
"""
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from decimal import Decimal
import datetime as dt


# --------------------------------------------------------------------------- #
# Policy knowledge base (rule-based Q&A)
# --------------------------------------------------------------------------- #
POLICY_DB = [
    {
        "keywords": ["leave", "casual", "cl"],
        "answer": "Casual Leave (CL): 12 days/year, paid, can be carried forward up to 6 days. "
                  "Requires manager approval via the leave workflow. Apply from Leaves → Apply Leave.",
    },
    {
        "keywords": ["sick", "sl", "medical"],
        "answer": "Sick Leave (SL): 12 days/year, paid. Medical certificate required for 3+ consecutive days. "
                  "Cannot be carried forward.",
    },
    {
        "keywords": ["earned", "el", "vacation", "privilege"],
        "answer": "Earned Leave (EL): 15 days/year, paid, encashable. Carry forward up to 30 days. "
                  "Requires 5 days notice to manager.",
    },
    {
        "keywords": ["maternity", "ml"],
        "answer": "Maternity Leave: 84 days, paid, per the Maternity Benefit Act 1961. "
                  "Applies to female employees who have completed 80 days of service.",
    },
    {
        "keywords": ["paternity", "pl"],
        "answer": "Paternity Leave: 5 days, paid, available within 6 months of child's birth.",
    },
    {
        "keywords": ["pf", "provident"],
        "answer": "Provident Fund (PF): 12% of basic salary contributed by employee, 12% by employer. "
                  "Mandatory for employees earning basic up to ₹15,000/month. "
                  "Credited to UAN monthly.",
    },
    {
        "keywords": ["esi"],
        "answer": "ESI: 0.75% employee + 3.25% employer of gross salary, applicable if gross ≤ ₹21,000/month. "
                  "Covers medical, sickness, maternity, disablement benefits.",
    },
    {
        "keywords": ["tds", "tax", "income"],
        "answer": "TDS is deducted as per the new regime slabs: 0% up to ₹3L, 5% to ₹6L, "
                  "10% to ₹9L, 15% to ₹12L, 20% to ₹15L, 30% above. 4% cess applies. "
                  "₹50,000 standard deduction included.",
    },
    {
        "keywords": ["professional", "pt"],
        "answer": "Professional Tax: state-specific monthly amount (e.g. ₹200 in Karnataka, Maharashtra). "
                  "Deducted only if you worked 15+ days in the month.",
    },
    {
        "keywords": ["attendance", "punch", "check"],
        "answer": "Attendance: 9:30 AM check-in, 18:30 PM check-out, 8h work day. "
                  "Late grace 15 minutes. Half-day threshold 4h. "
                  "Punch from Attendance → My Punch.",
    },
    {
        "keywords": ["probation", "confirmation"],
        "answer": "Probation: 3-6 months default. Confirmation review initiated 15 days before probation end date. "
                  "Manager + HR review required.",
    },
    {
        "keywords": ["resign", "notice"],
        "answer": "Resignation: Submit notice via My Portal → Resignation. Notice period 60 days for confirmed employees, 30 days for probation. "
                  "Exit clearance and full-and-final settlement processed before last working day.",
    },
    {
        "keywords": ["expense", "reimburse", "claim"],
        "answer": "Expenses: File from Expenses → New Claim. Approval workflow: Employee → Manager → Finance. "
                  "Reimbursed in next payroll cycle. Receipt mandatory for > ₹500.",
    },
    {
        "keywords": ["salary", "advance", "loan"],
        "answer": "Salary Advance: Up to 1 month's basic, interest-free. Repayment in 3 installments. "
                  "Requires manager + finance approval.",
    },
    {
        "keywords": ["work from home", "wfh", "remote"],
        "answer": "WFH: Allowed up to 8 days/month with manager approval. Mark attendance as WFH after punching. "
                  "Punch still required for payroll calculation.",
    },
    {
        "keywords": ["overtime", "ot"],
        "answer": "Overtime: 1.5x hourly rate (basic/240 per hour) for hours beyond scheduled shift. "
                  "Auto-calculated in payroll. Requires manager pre-approval for > 2h/day.",
    },
]


def answer_question(question, tenant=None):
    """Answer an HR policy question using the rule-based knowledge base."""
    q = (question or "").lower()
    matches = []
    for policy in POLICY_DB:
        score = sum(1 for kw in policy["keywords"] if kw in q)
        if score > 0:
            matches.append((score, policy["answer"]))
    if not matches:
        return ("I don't have a direct answer for that. Try asking about leave types, PF, ESI, TDS, "
                "attendance, probation, resignation, expenses, salary advance, WFH, or overtime. "
                "For complex queries, contact HR directly.")
    matches.sort(reverse=True)
    return matches[0][1]


# --------------------------------------------------------------------------- #
# Attendance anomaly detection
# --------------------------------------------------------------------------- #
def detect_attendance_anomalies(tenant, days=30):
    """Detect anomalies in attendance: frequent late, absent without leave, etc."""
    today = dt.date.today()
    start = today - dt.timedelta(days=days)
    from attendance.models import Attendance
    from employees.models import Employee

    anomalies = []
    employees = Employee.objects.for_tenant(tenant).filter(is_active=True)
    for emp in employees:
        records = Attendance.objects.for_tenant(tenant).filter(
            employee=emp, date__gte=start, date__lte=today,
        )
        late_count = records.filter(status="late").count()
        absent_count = records.filter(status="absent").count()
        if late_count >= 5:
            anomalies.append({
                "employee": emp.full_name,
                "code": emp.employee_code,
                "type": "Frequent Late Arrivals",
                "count": late_count,
                "severity": "high" if late_count >= 8 else "medium",
                "recommendation": "Counsel employee on punctuality; consider flexible hours if commute is the issue.",
            })
        if absent_count >= 3:
            anomalies.append({
                "employee": emp.full_name,
                "code": emp.employee_code,
                "type": "Frequent Absences",
                "count": absent_count,
                "severity": "high",
                "recommendation": "Schedule 1:1 to understand cause; review leave pattern.",
            })
    return anomalies


# --------------------------------------------------------------------------- #
# Turnover risk indicators
# --------------------------------------------------------------------------- #
def turnover_risk_indicators(tenant):
    """Flag employees with elevated turnover risk based on signals."""
    from employees.models import Employee
    from leaves.models import LeaveApplication
    from attendance.models import Attendance

    risks = []
    today = dt.date.today()
    employees = Employee.objects.for_tenant(tenant).filter(is_active=True)
    for emp in employees:
        score = 0
        signals = []
        # Long leave with no reason
        recent_long_leave = LeaveApplication.objects.for_tenant(tenant).filter(
            employee=emp, status="approved", days__gte=5,
            from_date__gte=today - dt.timedelta(days=90),
        ).exists()
        if recent_long_leave:
            score += 20
            signals.append("recent extended leave")
        # Tenure < 1 year (early attrition risk)
        if emp.tenure_years < 1:
            score += 15
            signals.append("low tenure (<1y)")
        # Frequent late arrivals
        late = Attendance.objects.for_tenant(tenant).filter(
            employee=emp, status="late", date__gte=today - dt.timedelta(days=30),
        ).count()
        if late >= 5:
            score += 25
            signals.append(f"{late} late arrivals in last month")
        # No-show absences
        absent = Attendance.objects.for_tenant(tenant).filter(
            employee=emp, status="absent", date__gte=today - dt.timedelta(days=30),
        ).count()
        if absent >= 2:
            score += 30
            signals.append(f"{absent} unexplained absences")
        if score >= 40:
            risks.append({
                "employee": emp.full_name,
                "code": emp.employee_code,
                "score": score,
                "signals": ", ".join(signals),
                "recommendation": "Schedule a check-in conversation with the reporting manager.",
            })
    risks.sort(key=lambda r: -r["score"])
    return risks[:10]


# --------------------------------------------------------------------------- #
# Payroll anomaly detection
# --------------------------------------------------------------------------- #
def detect_payroll_anomalies(tenant):
    """Flag payslips with unusual patterns."""
    from payroll.models import Payslip
    anomalies = []
    recent = Payslip.objects.for_tenant(tenant).order_by("-pay_period_end")[:50]
    avg_net = list(recent.aggregate(avg=Avg("net_pay")).values())[0] or Decimal("0")
    for p in recent:
        if p.net_pay > avg_net * Decimal("2"):
            anomalies.append({
                "type": "Unusually high net pay",
                "payslip": p.payslip_no,
                "employee": p.employee.full_name,
                "amount": float(p.net_pay),
                "avg": float(avg_net),
            })
        if p.overtime_amount > p.basic * Decimal("0.3"):
            anomalies.append({
                "type": "High overtime proportion",
                "payslip": p.payslip_no,
                "employee": p.employee.full_name,
                "overtime": float(p.overtime_amount),
                "basic": float(p.basic),
            })
    return anomalies


# --------------------------------------------------------------------------- #
# Natural-language report generation
# --------------------------------------------------------------------------- #
def generate_report_summary(tenant, report_type="headcount"):
    """Generate a short NL summary of a report."""
    from employees.models import Employee
    from attendance.models import Attendance
    from payroll.models import PayrollRun
    from leaves.models import LeaveApplication

    today = dt.date.today()

    if report_type == "headcount":
        total = Employee.objects.for_tenant(tenant).filter(is_active=True).count()
        new_this_month = Employee.objects.for_tenant(tenant).filter(
            joining_date__gte=dt.date(today.year, today.month, 1),
        ).count()
        exits_this_year = Employee.objects.for_tenant(tenant).filter(
            status__in=("resigned", "terminated"), exit_date__year=today.year,
        ).count()
        return (f"As of {today.strftime('%B %Y')}, the organization has {total} active employees. "
                f"{new_this_month} joined this month and {exits_this_year} exited this year.")

    if report_type == "attendance":
        records = Attendance.objects.for_tenant(tenant).filter(date=today)
        present = records.filter(status__in=("present", "late", "wfh", "field_duty")).count()
        absent = records.filter(status="absent").count()
        on_leave = records.filter(status="leave").count()
        return (f"Today {present} employees are present, {absent} absent, and {on_leave} on leave. "
                f"Attendance rate: {(present/(present+absent+on_leave)*100):.1f}% of expected workforce.")

    if report_type == "payroll":
        last = PayrollRun.objects.for_tenant(tenant).order_by("-pay_period_end").first()
        if not last:
            return "No payroll runs yet."
        return (f"Latest payroll '{last.name}' covered {last.total_employees} employees. "
                f"Gross ₹{last.total_gross:,}, deductions ₹{last.total_deductions:,}, "
                f"net payable ₹{last.total_net:,}.")

    if report_type == "leaves":
        pending = LeaveApplication.objects.for_tenant(tenant).filter(status="pending").count()
        approved = LeaveApplication.objects.for_tenant(tenant).filter(status="approved").count()
        return (f"{pending} leave applications are pending approval, {approved} have been approved year-to-date.")

    return "Unknown report type. Use: headcount, attendance, payroll, leaves."
