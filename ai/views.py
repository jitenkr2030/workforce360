"""AI HR assistant views."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from django.views.generic import TemplateView

from .engine import (
    answer_question, detect_attendance_anomalies,
    turnover_risk_indicators, detect_payroll_anomalies,
    generate_report_summary,
)


class AIAssistantView(LoginRequiredMixin, TemplateView):
    template_name = "ai/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "AI HR Assistant"
        return ctx


class AskView(LoginRequiredMixin, View):
    """POST a question, get back an answer."""

    def post(self, request):
        question = request.POST.get("question", "")
        tenant = getattr(request, "tenant", None)
        answer = answer_question(question, tenant=tenant)
        return JsonResponse({"question": question, "answer": answer})


class AnomaliesView(LoginRequiredMixin, TemplateView):
    template_name = "ai/anomalies.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        ctx.update({
            "page_title": "AI · Anomaly Detection",
            "attendance_anomalies": detect_attendance_anomalies(tenant) if tenant else [],
            "payroll_anomalies": detect_payroll_anomalies(tenant) if tenant else [],
            "turnover_risks": turnover_risk_indicators(tenant) if tenant else [],
        })
        return ctx


class ReportGeneratorView(LoginRequiredMixin, View):
    """POST a report request, get back an NL summary."""

    def post(self, request):
        report_type = request.POST.get("report_type", "headcount")
        tenant = getattr(request, "tenant", None)
        summary = generate_report_summary(tenant, report_type=report_type)
        return JsonResponse({"report_type": report_type, "summary": summary})
