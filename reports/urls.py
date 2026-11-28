from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportsIndexView.as_view(), name="index"),
    path("headcount/", views.HeadcountReport.as_view(), name="headcount"),
    path("attendance/", views.AttendanceReport.as_view(), name="attendance"),
    path("leaves/", views.LeavesReport.as_view(), name="leaves"),
    path("payroll/", views.PayrollReport.as_view(), name="payroll"),
    path("turnover/", views.TurnoverReport.as_view(), name="turnover"),
    path("expenses/", views.ExpensesReport.as_view(), name="expenses"),
    path("recruitment/", views.RecruitmentReport.as_view(), name="recruitment"),
    path("overtime/", views.OvertimeReport.as_view(), name="overtime"),
]
