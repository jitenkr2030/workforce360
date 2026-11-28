"""
Role-based dashboards.

`DashboardRouter` inspects the user's role and renders the correct dashboard.
Each role has its own view assembling real stats from the database.
"""
import datetime as dt
import json
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView

from accounts.models import User
from core.permissions import _user_role_code
from core.utils import month_range, inr, safe_div

from tenants.models import Organization, Subscription, Invoice
from employees.models import Employee
from attendance.models import Attendance
from leaves.models import LeaveApplication
from payroll.models import PayrollRun, Payslip
from tasks.models import Task
from expenses.models import ExpenseClaim
from recruitment.models import Job, JobApplication


class DashboardRouter(LoginRequiredMixin, TemplateView):
    """
    Inspect role and redirect to the right dashboard. Falls back to a generic
    dashboard if no role-specific one exists.
    """
    template_name = "dashboard/generic.html"

    def get(self, request, *args, **kwargs):
        code = _user_role_code(request.user)
        mapping = {
            "super_admin": "super_admin_dashboard",
            "owner": "owner_dashboard",
            "director": "owner_dashboard",
            "hr_admin": "hr_dashboard",
            "hr_executive": "hr_dashboard",
            "department_head": "manager_dashboard",
            "branch_manager": "manager_dashboard",
            "reporting_manager": "manager_dashboard",
            "project_manager": "manager_dashboard",
            "employee": "employee_dashboard",
            "contractor": "employee_dashboard",
            "finance_manager": "owner_dashboard",
            "accountant": "owner_dashboard",
            "office_admin": "manager_dashboard",
            "it_admin": "manager_dashboard",
            "auditor": "owner_dashboard",
        }
        if code in mapping:
            return redirect(mapping[code])
        return super().get(request, *args, **kwargs)


class SuperAdminDashboard(LoginRequiredMixin, TemplateView):
    """SaaS super-admin — all tenants."""
    template_name = "dashboard/super_admin.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenants = Organization.objects.all()
        active_subs = Subscription.objects.filter(is_active=True)
        monthly_revenue = active_subs.aggregate(total=Sum("monthly_revenue"))["total"] or Decimal("0")
        today = dt.date.today()
        renewing_this_month = active_subs.filter(renews_at__month=today.month, renews_at__year=today.year).count()
        total_employees = Employee.objects.filter(is_active=True).count()
        invoices_due = Invoice.objects.filter(status="issued").count()

        ctx.update({
            "total_tenants": tenants.count(),
            "active_tenants": tenants.filter(is_active=True).count(),
            "suspended_tenants": tenants.filter(is_suspended=True).count(),
            "monthly_revenue": monthly_revenue,
            "monthly_revenue_display": inr(monthly_revenue),
            "renewing_this_month": renewing_this_month,
            "total_employees": total_employees,
            "invoices_due": invoices_due,
            "tenants": tenants.order_by("-created_at")[:10],
            "by_industry": json.dumps([
                {"industry": d["industry"] or "—", "n": d["n"]}
                for d in tenants.values("industry").annotate(n=Count("id")).order_by("-n")
            ]),
        })
        return ctx


class OwnerDashboard(LoginRequiredMixin, TemplateView):
    """Organization owner / director / finance."""
    template_name = "dashboard/owner.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx

        employees = Employee.objects.for_tenant(tenant).filter(is_active=True)
        today = dt.date.today()
        attendance_today = Attendance.objects.for_tenant(tenant).filter(date=today)
        present_today = attendance_today.filter(status__in=("present", "late", "wfh", "field_duty", "overtime")).count()
        absent_today = attendance_today.filter(status="absent").count()
        on_leave_today = attendance_today.filter(status="leave").count()

        first, last = month_range(today)
        last_payroll = PayrollRun.objects.for_tenant(tenant).order_by("-pay_period_end").first()
        monthly_salary = Decimal("0")
        if last_payroll:
            monthly_salary = last_payroll.total_net
        pending_approvals = LeaveApplication.objects.for_tenant(tenant).filter(status="pending").count()

        ctx.update({
            "total_employees": employees.count(),
            "present_today": present_today,
            "absent_today": absent_today,
            "on_leave_today": on_leave_today,
            "monthly_salary": monthly_salary,
            "monthly_salary_display": inr(monthly_salary),
            "pending_approvals": pending_approvals,
            "branches_count": employees.values("branch").distinct().count(),
            "departments_count": employees.values("department").distinct().count(),
            "recent_employees": employees.order_by("-joining_date")[:6],
            "by_department": json.dumps([
                {"name": d["department__name"] or "—", "count": d["n"]}
                for d in employees.values("department__name").annotate(n=Count("id")).order_by("-n")[:8]
            ]),
            "by_branch": json.dumps([
                {"name": b["branch__name"] or "—", "count": b["n"]}
                for b in employees.values("branch__name").annotate(n=Count("id")).order_by("-n")
            ]),
            "last_payroll": last_payroll,
        })
        return ctx


class HRDashboard(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/hr.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        today = dt.date.today()

        employees = Employee.objects.for_tenant(tenant).filter(is_active=True)
        new_hires = employees.filter(joining_date__gte=dt.date(today.year, today.month, 1)).count()
        on_probation = employees.filter(employee_type="probation").count()
        pending_leaves = LeaveApplication.objects.for_tenant(tenant).filter(status="pending").count()
        pending_regularizations = (
            Attendance.objects.for_tenant(tenant)
            .filter(is_regularized=False, status="absent")
            .count()
        )
        open_jobs = Job.objects.for_tenant(tenant).filter(status="open").count()
        pipeline = JobApplication.objects.for_tenant(tenant).exclude(status__in=("hired", "rejected", "withdrawn")).count()
        pending_documents = 0  # simplified
        attendance_today = Attendance.objects.for_tenant(tenant).filter(date=today)
        attendance_exceptions = attendance_today.filter(status__in=("late", "absent", "early_leave")).count()

        ctx.update({
            "total_employees": employees.count(),
            "new_hires": new_hires,
            "on_probation": on_probation,
            "pending_leaves": pending_leaves,
            "pending_regularizations": pending_regularizations,
            "open_jobs": open_jobs,
            "pipeline": pipeline,
            "attendance_exceptions": attendance_exceptions,
            "pending_approvals_total": pending_leaves + pending_regularizations,
            "recent_applications": JobApplication.objects.for_tenant(tenant).order_by("-applied_at")[:5],
            "recent_hires": employees.order_by("-joining_date")[:6],
        })
        return ctx


class ManagerDashboard(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/manager.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        user = self.request.user
        if tenant is None:
            return ctx
        today = dt.date.today()

        try:
            me = Employee.objects.get(user=user, tenant=tenant)
        except Employee.DoesNotExist:
            me = None

        if me is None:
            direct_reports = Employee.objects.none()
            team_tasks = Task.objects.none()
        else:
            direct_reports = Employee.objects.for_tenant(tenant).filter(reporting_manager=me, is_active=True)
            team_tasks = Task.objects.for_tenant(tenant).filter(
                Q(assigned_to__in=direct_reports) | Q(assigned_to=me)
            )

        pending_team_tasks = team_tasks.filter(status__in=("todo", "in_progress", "blocked")).count()
        completed_tasks = team_tasks.filter(status="done").count()
        team_present = Attendance.objects.for_tenant(tenant).filter(
            employee__in=direct_reports, date=today,
            status__in=("present", "late", "wfh", "field_duty", "overtime"),
        ).count()
        pending_approvals = LeaveApplication.objects.for_tenant(tenant).filter(
            employee__in=direct_reports, status="pending",
        ).count()

        ctx.update({
            "direct_reports": direct_reports.count(),
            "pending_team_tasks": pending_team_tasks,
            "completed_tasks": completed_tasks,
            "team_present": team_present,
            "pending_approvals": pending_approvals,
            "team_members": direct_reports[:10],
            "team_tasks": team_tasks.order_by("-created_at")[:8],
            "pending_leave_applications": LeaveApplication.objects.for_tenant(tenant).filter(
                employee__in=direct_reports, status="pending",
            )[:6],
        })
        return ctx


class EmployeeDashboard(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/employee.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        user = self.request.user
        if tenant is None:
            return ctx

        try:
            me = Employee.objects.get(user=user, tenant=tenant)
        except Employee.DoesNotExist:
            return ctx

        today = dt.date.today()
        my_attendance_today = Attendance.objects.for_tenant(tenant).filter(employee=me, date=today).first()
        my_attendance_month = Attendance.objects.for_tenant(tenant).filter(
            employee=me, date__month=today.month, date__year=today.year,
        )
        present_count = my_attendance_month.filter(status__in=("present", "late", "wfh", "overtime")).count()
        late_count = my_attendance_month.filter(status="late").count()

        my_tasks = Task.objects.for_tenant(tenant).filter(assigned_to=me)
        my_pending_tasks = my_tasks.filter(status__in=("todo", "in_progress", "blocked"))
        my_recent_payslips = Payslip.objects.for_tenant(tenant).filter(employee=me).order_by("-pay_period_end")[:3]
        my_leaves_pending = LeaveApplication.objects.for_tenant(tenant).filter(employee=me, status="pending").count()
        my_leave_balances = me.leave_balances.filter(year=today.year)

        ctx.update({
            "employee": me,
            "my_attendance_today": my_attendance_today,
            "present_count": present_count,
            "late_count": late_count,
            "my_pending_tasks": my_pending_tasks.count(),
            "my_tasks": my_pending_tasks[:6],
            "my_recent_payslips": my_recent_payslips,
            "my_leaves_pending": my_leaves_pending,
            "my_leave_balances": my_leave_balances,
        })
        return ctx
