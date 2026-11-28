"""Announcements & messaging views."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .models import Announcement, Message, PolicyAcknowledgement


class CommunicationIndexView(LoginRequiredMixin, TemplateView):
    template_name = "communication/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        ctx.update({
            "page_title": "Communication",
            "announcements": Announcement.objects.for_tenant(tenant).order_by("-is_pinned", "-created_at")[:20],
        })
        return ctx


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body", "scope", "department", "branch",
                  "is_pinned", "is_emergency", "expires_at"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            from organization.models import Department, Branch
            self.fields["department"].queryset = Department.objects.for_tenant(tenant).filter(is_active=True)
            self.fields["branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["expires_at"].widget = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})
        self.fields["is_pinned"].widget.attrs.update({"class": "form-check-input"})
        self.fields["is_emergency"].widget.attrs.update({"class": "form-check-input"})


class AnnouncementCreateView(LoginRequiredMixin, CreateView):
    model = Announcement
    form_class = AnnouncementForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("communication:index")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        form.instance.posted_by = self.request.user
        form.instance.published_at = timezone.now()
        messages.success(self.request, "Announcement published.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Announcement"
        ctx["list_url"] = "communication:index"
        return ctx


class AnnouncementDetailView(LoginRequiredMixin, DetailView):
    template_name = "communication/detail.html"
    context_object_name = "announcement"

    def get_queryset(self):
        return Announcement.objects.for_tenant(self.request.tenant)


class InboxView(LoginRequiredMixin, TemplateView):
    """Simple in-app messaging inbox."""
    template_name = "communication/inbox.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["received"] = Message.objects.filter(recipient=self.request.user).order_by("-created_at")[:25]
        ctx["sent"] = Message.objects.filter(sender=self.request.user).order_by("-created_at")[:25]
        return ctx


class MessageForm(forms.Form):
    recipient = forms.ModelChoiceField(queryset=Employee.objects.none())
    body = forms.CharField(widget=forms.Textarea(attrs={"class": "form-control", "rows": 4}))


class ComposeView(LoginRequiredMixin, TemplateView):
    template_name = "communication/compose.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        employees_qs = Employee.objects.for_tenant(tenant).filter(is_active=True) if tenant else Employee.objects.none()
        ctx["form"] = MessageForm()
        ctx["form"].fields["recipient"].queryset = employees_qs
        ctx["form"].fields["recipient"].widget.attrs.update({"class": "form-control"})
        return ctx

    def post(self, request, *args, **kwargs):
        tenant = request.tenant
        employees_qs = Employee.objects.for_tenant(tenant).filter(is_active=True) if tenant else Employee.objects.none()
        form = MessageForm(request.POST)
        form.fields["recipient"].queryset = employees_qs
        if form.is_valid():
            emp = form.cleaned_data["recipient"]
            if emp.user_id:
                Message.objects.create(
                    sender=request.user,
                    recipient=emp.user,
                    body=form.cleaned_data["body"],
                )
                messages.success(request, "Message sent.")
                return redirect("communication:inbox")
        messages.error(request, "Could not send message.")
        return self.render_to_response({"form": form})
