"""DRF API — serializers + viewsets for the core resources.

All endpoints require authentication and are tenant-scoped via the
TenantScopedViewSet base class.
"""
from rest_framework import serializers, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import _user_role_code


class TenantScopedViewSet(viewsets.ModelViewSet):
    """Filter queryset by request.tenant; inject tenant on create."""
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = getattr(self.request, "tenant", None)
        if tenant is None and not self.request.user.is_superuser:
            return qs.none()
        if tenant is None:
            return qs
        try:
            qs.model._meta.get_field("tenant")
            return qs.filter(tenant=tenant)
        except Exception:
            return qs

    def perform_create(self, serializer):
        tenant = getattr(self.request, "tenant", None)
        kwargs = {}
        if tenant is not None:
            try:
                self.queryset.model._meta.get_field("tenant")
                kwargs["tenant"] = tenant
            except Exception:
                pass
        serializer.save(**kwargs)

    @action(detail=False, methods=["get"])
    def me(self, request):
        """Return the current user's profile."""
        u = request.user
        data = {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "role": _user_role_code(u),
            "is_superuser": u.is_superuser,
        }
        if hasattr(u, "employee_profile") and u.employee_profile:
            data["employee"] = {
                "id": u.employee_profile.id,
                "code": u.employee_profile.employee_code,
                "department": u.employee_profile.department.name if u.employee_profile.department_id else None,
                "designation": u.employee_profile.designation.name if u.employee_profile.designation_id else None,
            }
        return Response(data)


# --------------------------------------------------------------------------- #
# Serializers
# --------------------------------------------------------------------------- #
from employees.models import Employee
from organization.models import Department, Branch, Designation
from attendance.models import Attendance
from leaves.models import LeaveApplication, LeaveType, LeaveBalance
from payroll.models import Payslip, PayrollRun
from tasks.models import Task, Project


class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    department_name = serializers.StringRelatedField(source="department", read_only=True)
    designation_name = serializers.StringRelatedField(source="designation", read_only=True)
    branch_name = serializers.StringRelatedField(source="branch", read_only=True)

    class Meta:
        model = Employee
        fields = ["id", "employee_code", "first_name", "last_name", "full_name",
                  "work_email", "phone", "department_name", "designation_name",
                  "branch_name", "status", "employee_type", "joining_date"]


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code", "branch"]


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "name", "code", "city", "state", "is_headquarters"]


class AttendanceSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = Attendance
        fields = ["id", "date", "employee_code", "employee_name", "status",
                  "check_in", "check_out", "worked_hours", "late_minutes",
                  "overtime_hours"]


class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = ["id", "name", "code", "category", "max_per_year", "encashable"]


class LeaveBalanceSerializer(serializers.ModelSerializer):
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)
    available = serializers.DecimalField(max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = LeaveBalance
        fields = ["id", "leave_type_name", "year", "opening", "accrued", "used", "available"]


class LeaveApplicationSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)

    class Meta:
        model = LeaveApplication
        fields = ["id", "employee_name", "leave_type_name", "from_date", "to_date",
                  "days", "status", "reason", "applied_at"]


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = Payslip
        fields = ["id", "payslip_no", "employee_name", "employee_code",
                  "pay_period_start", "pay_period_end", "gross_earnings",
                  "total_deductions", "net_pay", "status"]


class TaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)

    class Meta:
        model = Task
        fields = ["id", "title", "description", "assigned_to_name", "project_name",
                  "priority", "status", "due_date", "progress_percent"]


# --------------------------------------------------------------------------- #
# Viewsets
# --------------------------------------------------------------------------- #
class EmployeeViewSet(TenantScopedViewSet):
    queryset = Employee.objects.filter(is_active=True)
    serializer_class = EmployeeSerializer
    search_fields = ["first_name", "last_name", "employee_code", "work_email"]
    filterset_fields = ["department", "branch", "status", "employee_type"]


class DepartmentViewSet(TenantScopedViewSet):
    queryset = Department.objects.filter(is_active=True)
    serializer_class = DepartmentSerializer


class BranchViewSet(TenantScopedViewSet):
    queryset = Branch.objects.filter(is_active=True)
    serializer_class = BranchSerializer


class AttendanceViewSet(TenantScopedViewSet):
    queryset = Attendance.objects.all()
    serializer_class = AttendanceSerializer
    filterset_fields = ["employee", "status", "date"]


class LeaveTypeViewSet(TenantScopedViewSet):
    queryset = LeaveType.objects.all()
    serializer_class = LeaveTypeSerializer


class LeaveApplicationViewSet(TenantScopedViewSet):
    queryset = LeaveApplication.objects.all()
    serializer_class = LeaveApplicationSerializer
    filterset_fields = ["status", "employee"]


class PayslipViewSet(TenantScopedViewSet):
    queryset = Payslip.objects.all()
    serializer_class = PayslipSerializer
    filterset_fields = ["status", "employee"]


class TaskViewSet(TenantScopedViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    filterset_fields = ["status", "priority", "assigned_to"]
