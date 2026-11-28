"""SaaS billing & subscription views."""
import datetime as dt
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views.generic import TemplateView, View

from tenants.models import Organization, Subscription, Invoice


class PlansView(LoginRequiredMixin, TemplateView):
    template_name = "billing/plans.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        plans = []
        for code, plan in settings.WORKFORCE360["PLANS"].items():
            plans.append({"code": code, **plan})
        ctx.update({
            "plans": plans,
            "current_subscription": getattr(self.request.tenant, "subscription", None) if self.request.tenant else None,
        })
        return ctx


class SubscriptionSuspendedView(LoginRequiredMixin, TemplateView):
    template_name = "billing/suspended.html"


class SubscribeView(LoginRequiredMixin, View):
    """Switch the current tenant to a plan. Stub — no payment gateway wired."""

    def post(self, request, plan_code):
        from tenants.models import Subscription
        tenant = request.tenant
        if tenant is None:
            messages.error(request, "No active tenant.")
            return redirect("billing:plans")
        plan = settings.WORKFORCE360["PLANS"].get(plan_code)
        if plan is None:
            messages.error(request, "Unknown plan.")
            return redirect("billing:plans")

        sub = getattr(tenant, "subscription", None)
        today = dt.date.today()
        if sub is None:
            sub = Subscription(
                tenant=tenant,
                started_at=today,
                renews_at=today.replace(day=1, month=today.month % 12 + 1) if today.month < 12 else today.replace(day=1, month=1, year=today.year + 1),
            )
        sub.plan_code = plan_code
        sub.employee_limit = plan["employee_limit"]
        sub.branch_limit = plan["branch_limit"]
        sub.is_active = True
        sub.monthly_revenue = Decimal(str(plan["price"]))
        sub.renews_at = today + dt.timedelta(days=30)
        sub.save()

        # Mark tenant as no longer suspended
        tenant.is_suspended = False
        tenant.save()

        # Raise an invoice
        invoice_no = f"INV-{tenant.id:04d}-{today.strftime('%Y%m%d')}"
        Invoice.objects.create(
            tenant=tenant,
            invoice_no=invoice_no,
            issued_at=today,
            due_at=today + dt.timedelta(days=15),
            amount=sub.monthly_revenue,
            tax=sub.monthly_revenue * Decimal("0.18"),
            total=sub.monthly_revenue * Decimal("1.18"),
            status="issued",
        )

        messages.success(request, f"Subscribed to {plan['name']} plan. Invoice raised.")
        return redirect("billing:plans")


class InvoicesView(LoginRequiredMixin, TemplateView):
    template_name = "billing/invoices.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.tenant:
            ctx["invoices"] = Invoice.objects.filter(tenant=self.request.tenant).order_by("-issued_at")
        else:
            ctx["invoices"] = Invoice.objects.all().order_by("-issued_at")[:20]
        return ctx
