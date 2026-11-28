"""Celery tasks for WorkForce 360.

* daily_reminders — license/document expiry, attendance reminders
* monthly_payroll_reminder — reminder to HR to run payroll
* send_notification — fire in-app notification (called from views)
"""
import datetime as dt
from celery import shared_task
from django.utils import timezone
from django.db.models import Count, Q


@shared_task
def send_daily_reminders():
    """Run daily at 9 AM. Check for expiring documents, licences, and pending approvals."""
    from tenants.models import Organization
    from documents.models import DocumentExpiry
    from compliance.models import LicenceRegistration
    from workflows.models import ApprovalRequest
    from notifications.models import Notification, notify_user

    today = dt.date.today()
    remind_in_days = 7

    # Document expiry
    for expiry in DocumentExpiry.objects.filter(
        expires_at__lte=today + dt.timedelta(days=remind_in_days), reminded=False,
    ):
        # Notify the employee's user if linked
        emp = expiry.document.employee
        if emp and emp.user_id:
            notify_user(
                emp.user,
                title=f"Document expiring: {expiry.document.name}",
                body=f"Expires on {expiry.expires_at}. Please renew.",
                category="document_expiry",
            )
        expiry.reminded = True
        expiry.save()

    # Licence expiry
    for lic in LicenceRegistration.objects.filter(
        expires_at__isnull=False,
        expires_at__lte=today + dt.timedelta(days=remind_in_days),
    ):
        # Notify tenant admins
        for user in lic.tenant.users.filter(is_staff=True):
            notify_user(
                user,
                title=f"Licence expiring: {lic.name}",
                body=f"Licence {lic.licence_number} expires on {lic.expires_at}.",
                category="licence_expiry",
            )

    # Approval reminders — pending > 24h
    cutoff = timezone.now() - dt.timedelta(hours=24)
    pending = ApprovalRequest.objects.filter(
        status="pending", submitted_at__lt=cutoff,
    )
    for req in pending:
        if req.requested_by_id:
            notify_user(
                req.requested_by,
                title=f"Approval pending for >24h: {req.entity_type} #{req.entity_id}",
                body=f"Workflow: {req.workflow.name}. Current step: {req.current_step.name if req.current_step else '—'}",
                category="approval_overdue",
            )

    return {"document_expiries": 0, "licence_expiries": 0, "approvals_overdue": pending.count()}


@shared_task
def send_monthly_payroll_reminder():
    """Run on the 25th of each month — remind HR to run payroll."""
    from tenants.models import Organization
    from notifications.models import notify_user
    from accounts.models import Role

    today = dt.date.today()
    hr_role = Role.objects.filter(code="hr_admin").first()
    if not hr_role:
        return {"notified": 0}

    count = 0
    for tenant in Organization.objects.filter(is_active=True, is_suspended=False):
        for user in tenant.users.filter(role=hr_role):
            notify_user(
                user,
                title=f"Payroll reminder for {today.strftime('%B %Y')}",
                body="Please initiate this month's payroll run by end of business.",
                category="payroll_reminder",
            )
            count += 1
    return {"notified": count}


@shared_task
def generate_monthly_attendance():
    """Auto-close open attendance at month end (no check-out -> mark as full day with last punch)."""
    from attendance.models import Attendance
    from django.db.models import Q

    today = dt.date.today()
    if today.day != 1:
        return {"skipped": "not month start"}

    last_month_end = today - dt.timedelta(days=1)
    open_records = Attendance.objects.filter(
        date__month=last_month_end.month, date__year=last_month_end.year,
        check_in__isnull=False, check_out__isnull=True,
    )
    count = 0
    for rec in open_records:
        # Mark as full day with check-in time + 8 hours
        from datetime import timedelta
        rec.check_out = rec.check_in + timedelta(hours=8)
        rec.worked_hours = 8
        rec.notes = (rec.notes or "") + " | Auto-closed at month end"
        rec.save()
        count += 1
    return {"auto_closed": count}
