"""Attendance views — punch in/out + daily summary."""
import datetime as dt
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, TemplateView

from core.permissions import role_required
from employees.models import Employee
from .models import PunchRecord, Attendance


class AttendanceIndexView(LoginRequiredMixin, TemplateView):
    template_name = "attendance/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        today = dt.date.today()
        records = Attendance.objects.for_tenant(tenant).filter(date=today).select_related(
            "employee", "employee__department", "employee__branch",
        )
        ctx.update({
            "page_title": "Attendance",
            "today": today,
            "records": records,
            "present_count": records.filter(status__in=("present", "late", "wfh", "field_duty", "overtime")).count(),
            "absent_count": records.filter(status="absent").count(),
            "on_leave_count": records.filter(status="leave").count(),
            "late_count": records.filter(status="late").count(),
        })
        return ctx


class PunchView(LoginRequiredMixin, View):
    """HTMX-friendly punch in/out endpoint."""

    def get(self, request):
        tenant = request.tenant
        try:
            employee = Employee.objects.get(user=request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.warning(request, "Your user is not linked to an employee record.")
            return redirect("attendance:index")

        today = dt.date.today()
        attendance, _ = Attendance.objects.get_or_create(
            tenant=tenant, employee=employee, date=today,
            defaults={"status": "present"},
        )
        last_punch = PunchRecord.objects.filter(
            tenant=tenant, employee=employee,
        ).order_by("-punch_time").first()

        return render(request, "attendance/punch.html", {
            "employee": employee,
            "attendance": attendance,
            "last_punch": last_punch,
        })

    def post(self, request):
        tenant = request.tenant
        try:
            employee = Employee.objects.get(user=request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.warning(request, "Your user is not linked to an employee record.")
            return redirect("attendance:index")

        now = timezone.now()
        today = now.date()
        last_punch = PunchRecord.objects.filter(
            tenant=tenant, employee=employee,
        ).order_by("-punch_time").first()

        punch_type = "in"
        if last_punch and last_punch.punch_type == "in" and last_punch.punch_time.date() == today:
            punch_type = "out"

        PunchRecord.objects.create(
            tenant=tenant, employee=employee,
            punch_time=now, punch_type=punch_type,
            source="web",
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        attendance, _ = Attendance.objects.get_or_create(
            tenant=tenant, employee=employee, date=today,
            defaults={"status": "present"},
        )
        if punch_type == "in":
            attendance.check_in = now
        else:
            attendance.check_out = now
            if attendance.check_in:
                worked = (now - attendance.check_in).total_seconds() / 3600
                attendance.worked_hours = Decimal(str(round(worked, 2)))
        attendance.save()

        messages.success(request, f"Checked {punch_type} at {now:%H:%M:%S}.")
        if request.htmx:
            return HttpResponse(
                f'<div class="alert alert-success">Checked {punch_type} at {now:%H:%M:%S}.</div>'
            )
        return redirect("attendance:punch")
