"""
Reports & analytics — 8+ key reports with CSV export.

Each report view computes its data and renders either HTML or CSV based on
the ?format= query parameter.
"""
import datetime as dt
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q, Avg
from django.http import HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from core.crud import export_queryset_csv
from core.utils import inr, month_range
from employees.models import Employee
from attendance.models import Attendance
from leaves.models import LeaveApplication, LeaveBalance
from payroll.models import PayrollRun, Payslip
from expenses.models import ExpenseClaim
from recruitment.models import JobApplication


class ReportsIndexView(LoginRequiredMixin, TemplateView):
    template_name = "reports/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Reports & Analytics"
        ctx["reports"] = [
            {"code": "headcount", "name": "Employee Headcount", "desc": "Total, by department, by branch, by type"},
            {"code": "attendance", "name": "Attendance Summary", "desc": "Daily/monthly present, absent, late, leave"},
            {"code": "leaves", "name": "Leave Analytics", "desc": "Usage, balances, pending applications"},
            {"code": "payroll", "name": "Payroll Expenditure", "desc": "Monthly gross, deductions, net"},
            {"code": "turnover", "name": "Employee Turnover", "desc": "Joinees vs exits, attrition rate"},
            {"code": "expenses", "name": "Expense Analysis", "desc": "By category, by employee, status"},
            {"code": "recruitment", "name": "Recruitment Pipeline", "desc": "Open jobs, candidates by stage"},
            {"code": "overtime", "name": "Overtime Report", "desc": "Hours & cost by employee"},
        ]
        return ctx


class ReportBase(LoginRequiredMixin, TemplateView):
    """Subclasses compute the data; render HTML or CSV."""

    report_code = ""
    report_name = ""
    template_name = "reports/report.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.report_name
        ctx["report_code"] = self.report_code
        ctx["report_name"] = self.report_name
        ctx["data"] = self.compute_data(self.request.tenant)
        return ctx

    def get(self, request, *args, **kwargs):
        if request.GET.get("format") == "csv":
            return self.export_csv(request.tenant)
        return super().get(request, *args, **kwargs)

    def compute_data(self, tenant):
        """Override in subclasses. Return dict with 'columns' (list of (attr,label)) and 'rows'."""
        return {"columns": [], "rows": []}

    def export_csv(self, tenant):
        data = self.compute_data(tenant)
        # Build a dummy queryset-like list of dicts
        import csv
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{self.report_code}.csv"'
        writer = csv.writer(response)
        writer.writerow([label for _, label in data["columns"]])
        for row in data["rows"]:
            writer.writerow([row.get(attr, "") for attr, _ in data["columns"]])
        return response


class HeadcountReport(ReportBase):
    report_code = "headcount"
    report_name = "Employee Headcount"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        qs = Employee.objects.for_tenant(tenant).filter(is_active=True)
        today = dt.date.today()
        by_dept = list(qs.values("department__name").annotate(count=Count("id")).order_by("-count"))
        by_branch = list(qs.values("branch__name").annotate(count=Count("id")).order_by("-count"))
        by_type = list(qs.values("employee_type").annotate(count=Count("id")).order_by("-count"))
        total = qs.count()
        new_this_month = qs.filter(joining_date__gte=dt.date(today.year, today.month, 1)).count()
        return {
            "columns": [("department__name", "Department"), ("count", "Employees")],
            "rows": by_dept,
            "extras": {
                "total": total,
                "new_this_month": new_this_month,
                "by_branch": by_branch,
                "by_type": by_type,
            },
        }


class AttendanceReport(ReportBase):
    report_code = "attendance"
    report_name = "Attendance Summary"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        today = dt.date.today()
        first, last = month_range(today)
        records = Attendance.objects.for_tenant(tenant).filter(date__gte=first, date__lte=last)
        by_status = list(records.values("status").annotate(count=Count("id")).order_by("-count"))
        by_employee = list(
            records.values("employee__employee_code", "employee__first_name", "employee__last_name")
            .annotate(present=Count("id", filter=Q(status__in=["present","late","wfh","field_duty"])))
            .annotate(late=Count("id", filter=Q(status="late")))
            .annotate(absent=Count("id", filter=Q(status="absent")))
            .order_by("-present")[:20]
        )
        # Synthesize full_name for each row
        for row in by_employee:
            row["employee__full_name"] = f"{row.pop('employee__first_name', '')} {row.pop('employee__last_name', '')}".strip()
        return {
            "columns": [("employee__full_name","Employee"), ("employee__employee_code","Code"),
                        ("present","Present"), ("late","Late"), ("absent","Absent")],
            "rows": by_employee,
            "extras": {"by_status": by_status, "month": first.strftime("%B %Y")},
        }


class LeavesReport(ReportBase):
    report_code = "leaves"
    report_name = "Leave Analytics"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        today = dt.date.today()
        apps = LeaveApplication.objects.for_tenant(tenant)
        by_status = list(apps.values("status").annotate(count=Count("id")))
        by_type = list(apps.values("leave_type__name").annotate(count=Count("id"), days=Sum("days")).order_by("-count"))
        balances = LeaveBalance.objects.for_tenant(tenant).filter(year=today.year)
        total_used = balances.aggregate(t=Sum("used"))["t"] or Decimal("0")
        total_accrued = balances.aggregate(t=Sum("accrued"))["t"] or Decimal("0")
        return {
            "columns": [("leave_type__name","Leave Type"), ("count","Applications"), ("days","Total Days")],
            "rows": by_type,
            "extras": {"by_status": by_status, "total_used": total_used, "total_accrued": total_accrued},
        }


class PayrollReport(ReportBase):
    report_code = "payroll"
    report_name = "Payroll Expenditure"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        runs = PayrollRun.objects.for_tenant(tenant).order_by("-pay_period_start")
        rows = list(runs.values("name", "pay_period_start", "total_employees",
                                "total_gross", "total_deductions", "total_net"))
        total_ytd = runs.aggregate(t=Sum("total_net"))["t"] or Decimal("0")
        return {
            "columns": [("name","Run"), ("pay_period_start","Period Start"), ("total_employees","Employees"),
                        ("total_gross","Gross"), ("total_deductions","Deductions"), ("total_net","Net")],
            "rows": rows,
            "extras": {"total_ytd": total_ytd},
        }


class TurnoverReport(ReportBase):
    report_code = "turnover"
    report_name = "Employee Turnover"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        today = dt.date.today()
        qs = Employee.objects.for_tenant(tenant)
        active = qs.filter(is_active=True).count()
        joined_ytd = qs.filter(joining_date__year=today.year).count()
        exited_ytd = qs.filter(status__in=("resigned", "terminated"), exit_date__year=today.year).count()
        attrition_rate = (exited_ytd / active * 100) if active else 0
        return {
            "columns": [("year","Year"), ("joined","Joined"), ("exited","Exited")],
            "rows": [{"year": today.year, "joined": joined_ytd, "exited": exited_ytd}],
            "extras": {"active": active, "attrition_rate": round(attrition_rate, 2)},
        }


class ExpensesReport(ReportBase):
    report_code = "expenses"
    report_name = "Expense Analysis"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        claims = ExpenseClaim.objects.for_tenant(tenant)
        by_category = list(claims.values("category__name").annotate(
            count=Count("id"), total=Sum("amount"),
        ).order_by("-total"))
        by_status = list(claims.values("status").annotate(count=Count("id"), total=Sum("amount")))
        return {
            "columns": [("category__name","Category"), ("count","Claims"), ("total","Total ₹")],
            "rows": by_category,
            "extras": {"by_status": by_status},
        }


class RecruitmentReport(ReportBase):
    report_code = "recruitment"
    report_name = "Recruitment Pipeline"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        from recruitment.models import Job
        jobs = Job.objects.for_tenant(tenant)
        by_status = list(jobs.values("status").annotate(count=Count("id")))
        apps = JobApplication.objects.for_tenant(tenant)
        by_app_status = list(apps.values("status").annotate(count=Count("id")))
        return {
            "columns": [("status","Status"), ("count","Count")],
            "rows": by_app_status,
            "extras": {"jobs_by_status": by_status, "total_open": jobs.filter(status="open").count()},
        }


class OvertimeReport(ReportBase):
    report_code = "overtime"
    report_name = "Overtime Report"

    def compute_data(self, tenant):
        if tenant is None:
            return {"columns": [], "rows": []}
        today = dt.date.today()
        first, last = month_range(today)
        records = Attendance.objects.for_tenant(tenant).filter(
            date__gte=first, date__lte=last, overtime_hours__gt=0,
        )
        by_employee = list(
            records.values("employee__employee_code", "employee__first_name", "employee__last_name")
            .annotate(hours=Sum("overtime_hours"))
            .order_by("-hours")
        )
        for row in by_employee:
            row["employee__full_name"] = f"{row.pop('employee__first_name', '')} {row.pop('employee__last_name', '')}".strip()
        return {
            "columns": [("employee__full_name","Employee"), ("employee__employee_code","Code"),
                        ("hours","OT Hours")],
            "rows": by_employee,
            "extras": {"month": first.strftime("%B %Y")},
        }
