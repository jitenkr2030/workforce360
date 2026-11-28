"""Root URL configuration."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from dashboard import views as dashboard_views

urlpatterns = [
    path("", RedirectView.as_view(url="/dashboard/", permanent=False), name="home"),

    path("admin/", admin.site.urls),

    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),

    path("dashboard/", dashboard_views.DashboardRouter.as_view(), name="dashboard"),
    path("dashboard/super-admin/", dashboard_views.SuperAdminDashboard.as_view(), name="super_admin_dashboard"),
    path("dashboard/owner/", dashboard_views.OwnerDashboard.as_view(), name="owner_dashboard"),
    path("dashboard/hr/", dashboard_views.HRDashboard.as_view(), name="hr_dashboard"),
    path("dashboard/manager/", dashboard_views.ManagerDashboard.as_view(), name="manager_dashboard"),
    path("dashboard/employee/", dashboard_views.EmployeeDashboard.as_view(), name="employee_dashboard"),

    path("organization/", include(("organization.urls", "organization"), namespace="organization")),
    path("employees/", include(("employees.urls", "employees"), namespace="employees")),
    path("attendance/", include(("attendance.urls", "attendance"), namespace="attendance")),
    path("leaves/", include(("leaves.urls", "leaves"), namespace="leaves")),
    path("shifts/", include(("shifts.urls", "shifts"), namespace="shifts")),
    path("payroll/", include(("payroll.urls", "payroll"), namespace="payroll")),
    path("tasks/", include(("tasks.urls", "tasks"), namespace="tasks")),
    path("performance/", include(("performance.urls", "performance"), namespace="performance")),
    path("expenses/", include(("expenses.urls", "expenses"), namespace="expenses")),
    path("assets/", include(("assets.urls", "assets"), namespace="assets")),
    path("training/", include(("training.urls", "training"), namespace="training")),
    path("grievances/", include(("grievances.urls", "grievances"), namespace="grievances")),
    path("visitors/", include(("visitors.urls", "visitors"), namespace="visitors")),
    path("documents/", include(("documents.urls", "documents"), namespace="documents")),
    path("compliance/", include(("compliance.urls", "compliance"), namespace="compliance")),
    path("contractors/", include(("contractors.urls", "contractors"), namespace="contractors")),
    path("recruitment/", include(("recruitment.urls", "recruitment"), namespace="recruitment")),
    path("workflows/", include(("workflows.urls", "workflows"), namespace="workflows")),
    path("notifications/", include(("notifications.urls", "notifications"), namespace="notifications")),
    path("billing/", include(("billing.urls", "billing"), namespace="billing")),
    path("portal/", include(("portal.urls", "portal"), namespace="portal")),
    # Newly added
    path("communication/", include(("communication.urls", "communication"), namespace="communication")),
    path("ai/", include(("ai.urls", "ai"), namespace="ai")),
    path("reports/", include(("reports.urls", "reports"), namespace="reports")),
    path("api/v1/", include(("core.api_urls", "core_api"), namespace="api")),

    # HTMX partials
    path("htmx/", include(("core.urls", "core"), namespace="core")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
