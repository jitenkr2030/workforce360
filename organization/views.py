"""Organization module views."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views.generic import TemplateView

from organization.models import Company, Branch, Department, Designation, HolidayCalendar


class OrganizationIndexView(LoginRequiredMixin, TemplateView):
    template_name = "organization/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        ctx.update({
            "page_title": "Organization",
            "companies": Company.objects.for_tenant(tenant).filter(is_active=True),
            "branches": Branch.objects.for_tenant(tenant).filter(is_active=True),
            "departments": Department.objects.for_tenant(tenant).filter(is_active=True),
            "designations": Designation.objects.for_tenant(tenant),
            "holidays": HolidayCalendar.objects.for_tenant(tenant).order_by("-date")[:10],
        })
        return ctx
