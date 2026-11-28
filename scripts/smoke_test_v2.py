"""Comprehensive smoke test for the expanded WorkForce 360."""
import os, sys
sys.path.insert(0, "/home/z/my-project/workforce360")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workforce360.settings")
import django
django.setup()

from django.test import Client

USERS = [
    ("admin", "admin", "super admin"),
    ("owner", "owner123", "org owner"),
    ("hr", "hr123", "hr admin"),
    ("vikram", "vikram123", "manager"),
    ("arjun", "arjun123", "employee"),
]

print("=" * 70)
print("WorkForce 360 v2 — Comprehensive Smoke Test")
print("=" * 70)

# Test login for each role
for username, pw, role in USERS:
    c = Client()
    ok = c.login(username=username, password=pw)
    if not ok:
        print(f"  [{role:12s}] {username:8s} LOGIN FAILED")
        continue
    r = c.get("/dashboard/", follow=True)
    print(f"  [{role:12s}] {username:8s} OK -> {r.request['PATH_INFO']}")

# Test ALL URLs as HR
c = Client()
c.login(username="hr", password="hr123")
print("\n" + "=" * 70)
print("Module access (HR role)")
print("=" * 70)
paths = [
    # Dashboards
    "/dashboard/", "/dashboard/super-admin/", "/dashboard/owner/",
    "/dashboard/hr/", "/dashboard/manager/", "/dashboard/employee/",
    # Core modules
    "/employees/", "/employees/create/", "/employees/1/",
    "/employees/lifecycle/",
    "/attendance/", "/attendance/punch/",
    "/leaves/", "/leaves/create/",
    "/payroll/", "/payroll/run/", "/payroll/extras/",
    "/payroll/extras/advance/", "/payroll/extras/reimbursement/",
    "/payroll/payslip/1/",
    "/tasks/", "/tasks/create/", "/tasks/1/",
    "/organization/",
    # Scaffolded (now with full CRUD)
    "/shifts/", "/shifts/create/",
    "/assets/", "/assets/create/",
    "/training/", "/training/create/",
    "/grievances/", "/grievances/create/",
    "/visitors/", "/visitors/create/",
    "/documents/", "/documents/create/",
    "/compliance/", "/compliance/create/",
    "/contractors/", "/contractors/create/",
    "/performance/", "/performance/kpi/create/", "/performance/review/create/",
    # Workflows
    "/workflows/", "/workflows/create/",
    # Communication
    "/communication/", "/communication/create/", "/communication/inbox/",
    "/communication/compose/",
    # AI
    "/ai/", "/ai/anomalies/",
    # Reports
    "/reports/", "/reports/headcount/", "/reports/attendance/",
    "/reports/leaves/", "/reports/payroll/", "/reports/turnover/",
    "/reports/expenses/", "/reports/recruitment/", "/reports/overtime/",
    # Reports with CSV export
    "/reports/headcount/?format=csv",
    "/reports/payroll/?format=csv",
    # Billing
    "/billing/", "/billing/invoices/",
    # Recruitment
    "/recruitment/", "/recruitment/create/",
    # Expenses
    "/expenses/", "/expenses/create/",
    # Notifications
    "/notifications/",
    # Portal
    "/portal/",
    # API
    "/api/v1/", "/api/v1/employees/", "/api/v1/departments/",
    "/api/v1/branches/", "/api/v1/attendance/", "/api/v1/leave-types/",
    "/api/v1/leave-applications/", "/api/v1/payslips/", "/api/v1/tasks/",
    "/api/v1/employees/me/",
]
errors = 0
for path in paths:
    r = c.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 301, 302) else "!! "
    if flag == "!! ":
        errors += 1
    print(f"  {flag} {path:50s} {r.status_code}")

print(f"\nTotal paths: {len(paths)}, errors: {errors}")

# Test employee role
c2 = Client()
c2.login(username="arjun", password="arjun123")
print("\n" + "=" * 70)
print("Employee role (arjun)")
print("=" * 70)
emp_paths = [
    "/dashboard/", "/portal/", "/attendance/punch/", "/leaves/create/",
    "/expenses/create/", "/communication/", "/communication/inbox/",
    "/communication/compose/", "/ai/", "/ai/anomalies/",
    "/reports/",  # employees can see the list
]
for path in emp_paths:
    r = c2.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 301, 302) else "!! "
    if flag == "!! ":
        errors += 1
    print(f"  {flag} {path:40s} {r.status_code}")

print("\n" + "=" * 70)
print(f"Done. Total errors: {errors}")
print("=" * 70)
