"""Authentication views: login, logout, password change."""
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

from .forms import LoginForm


class LoginView(auth_views.LoginView):
    form_class = LoginForm
    template_name = "registration/login.html"
    redirect_authenticated_user = True


class LogoutView(auth_views.LogoutView):
    next_page = "/accounts/login/"


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/profile.html"


class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")


login = LoginView.as_view()
logout = LogoutView.as_view()
profile = ProfileView.as_view()
password_change = PasswordChangeView.as_view()
