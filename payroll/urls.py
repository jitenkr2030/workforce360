from django.urls import path
from . import views
from .extras_views import (
    PayrollExtrasIndexView, SalaryAdvanceCreateView, ReimbursementCreateView,
)

app_name = "payroll"

urlpatterns = [
    path("", views.PayrollIndexView.as_view(), name="index"),
    path("run/", views.PayrollRunView.as_view(), name="run"),
    path("run/<int:pk>/", views.PayrollRunDetailView.as_view(), name="run_detail"),
    path("payslip/<int:pk>/", views.PayslipDetailView.as_view(), name="payslip_detail"),
    path("extras/", PayrollExtrasIndexView.as_view(), name="extras"),
    path("extras/advance/", SalaryAdvanceCreateView.as_view(), name="advance_create"),
    path("extras/reimbursement/", ReimbursementCreateView.as_view(), name="reimbursement_create"),
]
