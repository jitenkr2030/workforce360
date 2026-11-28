"""Smoke test all role logins and dashboards using Django test client."""
import os
import sys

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

print("=" * 60)
print("WorkForce 360 - Smoke test")
print("=" * 60)

for username, pw, role in USERS:
    c = Client()
    ok = c.login(username=username, password=pw)
    if not ok:
        print(f"  [{role:12s}] {username:8s} LOGIN FAILED")
        continue
    r = c.get("/dashboard/", follow=True)
    final = r.request["PATH_INFO"]
    print(f"  [{role:12s}] {username:8s} login OK -> /dashboard/ -> {final} ({r.status_code})")

# Now test every module URL as HR admin
c = Client()
c.login(username="hr", password="hr123")
print("\n" + "=" * 60)
print("Module access tests as HR admin")
print("=" * 60)
paths = [
    "/dashboard/",
    "/dashboard/super-admin/",
    "/dashboard/owner/",
    "/dashboard/hr/",
    "/dashboard/manager/",
    "/dashboard/employee/",
    "/employees/",
    "/employees/create/",
    "/employees/1/",
    "/attendance/",
    "/attendance/punch/",
    "/leaves/",
    "/leaves/create/",
    "/payroll/",
    "/payroll/run/",
    "/payroll/payslip/1/",
    "/tasks/",
    "/tasks/create/",
    "/organization/",
    "/portal/",
    "/billing/",
    "/billing/invoices/",
    "/recruitment/",
    "/recruitment/create/",
    "/expenses/",
    "/expenses/create/",
    "/notifications/",
    "/compliance/",
    "/contractors/",
    "/grievances/",
    "/visitors/",
    "/documents/",
    "/assets/",
    "/training/",
    "/shifts/",
    "/performance/",
    "/workflows/",
]
for path in paths:
    r = c.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 302) else "!! "
    print(f"  {flag} {path:32s} {r.status_code}")

# Test employee role dashboard & portal
c2 = Client()
c2.login(username="arjun", password="arjun123")
print("\n" + "=" * 60)
print("Employee role access tests (arjun)")
print("=" * 60)
for path in ["/dashboard/", "/portal/", "/attendance/punch/", "/leaves/create/", "/expenses/create/", "/payroll/payslip/1/"]:
    r = c2.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 302) else "!! "
    print(f"  {flag} {path:32s} {r.status_code}")

# Test owner role
c3 = Client()
c3.login(username="owner", password="owner123")
print("\n" + "=" * 60)
print("Owner role access tests")
print("=" * 60)
for path in ["/dashboard/", "/employees/", "/payroll/", "/payroll/run/", "/billing/", "/organization/"]:
    r = c3.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 302) else "!! "
    print(f"  {flag} {path:32s} {r.status_code}")

print("\n" + "=" * 60)
print("Done")
print("=" * 60)
