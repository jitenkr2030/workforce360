"""Employee self-service portal — unified entry point for everyday employee actions."""
import datetime as dt

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views.generic import TemplateView

from employees.models import Employee
from attendance.models import Attendance
from leaves.models import LeaveApplication, LeaveBalance
from payroll.models import Payslip
from tasks.models import Task


class PortalIndexView(LoginRequiredMixin, TemplateView):
    template_name = "portal/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        user = self.request.user
        if tenant is None:
            return ctx

        try:
            me = Employee.objects.get(user=user, tenant=tenant)
        except Employee.DoesNotExist:
            ctx["no_employee"] = True
            return ctx

        today = dt.date.today()
        ctx.update({
            "employee": me,
            "today_attendance": Attendance.objects.filter(employee=me, date=today).first(),
            "month_attendance": Attendance.objects.filter(
                employee=me, date__month=today.month, date__year=today.year,
            ),
            "my_leaves": LeaveApplication.objects.filter(employee=me).order_by("-applied_at")[:5],
            "my_balances": LeaveBalance.objects.filter(employee=me, year=today.year),
            "my_payslips": Payslip.objects.filter(employee=me).order_by("-pay_period_end")[:3],
            "my_tasks": Task.objects.filter(assigned_to=me, status__in=("todo", "in_progress", "blocked")).order_by("-created_at")[:6],
        })
        return ctx
