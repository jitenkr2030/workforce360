"""DRF API URL configuration."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from core.api import (
    EmployeeViewSet, DepartmentViewSet, BranchViewSet,
    AttendanceViewSet, LeaveTypeViewSet, LeaveApplicationViewSet,
    PayslipViewSet, TaskViewSet,
)

router = DefaultRouter()
router.register("employees", EmployeeViewSet)
router.register("departments", DepartmentViewSet)
router.register("branches", BranchViewSet)
router.register("attendance", AttendanceViewSet)
router.register("leave-types", LeaveTypeViewSet)
router.register("leave-applications", LeaveApplicationViewSet)
router.register("payslips", PayslipViewSet)
router.register("tasks", TaskViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
