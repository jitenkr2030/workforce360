"""
Seed script — populates WorkForce 360 with a demo SaaS super-admin,
an IT-services tenant, full org structure, sample employees, attendance,
leaves, payroll, and a starter workflow.

Run:  python manage.py seed_demo
"""
import datetime as dt
import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User, Role
from tenants.models import Organization, Subscription, TenantSettings, Module, TenantModule
from organization.models import Company, Branch, Department, Designation, HolidayCalendar
from employees.models import Employee, EmploymentHistory
from attendance.models import Attendance, PunchRecord, AttendancePolicy
from leaves.models import LeaveType, LeaveBalance, LeaveApplication
from shifts.models import Shift, ShiftAssignment
from payroll.models import SalaryStructure, EmployeeSalaryStructure, PayrollRun
from payroll.services import run_payroll
from tasks.models import Project, Task
from expenses.models import ExpenseCategory
from workflows.models import Workflow, ApprovalStep


FIRST_NAMES = ["Rajesh", "Anita", "Vikram", "Sneha", "Arjun", "Priya", "Rahul",
               "Deepa", "Manish", "Kavya", "Suresh", "Anjali", "Rohit", "Nisha",
               "Amit", "Pooja", "Karthik", "Meena", "Siddharth", "Divya"]
LAST_NAMES = ["Sharma", "Patel", "Reddy", "Iyer", "Nair", "Gupta", "Singh",
              "Verma", "Mehta", "Rao", "Joshi", "Kapoor", "Bose", "Das",
              "Khanna", "Menon", "Pillai", "Banerjee", "Chowdhury", "Desai"]

# Note: First 3 entries (Rajesh, Anita, Vikram) are skipped because owner=Anand, hr=Sneha, eng_mgr=Vikram
# already use those names. Start the loop at index 4 (Arjun) to avoid username collision on "sneha".

DEPARTMENTS = ["Engineering", "Sales", "Marketing", "HR", "Finance",
               "Operations", "Customer Success", "IT Support"]
DESIGNATIONS = [
    ("Junior Engineer", "J1"), ("Software Engineer", "S1"),
    ("Senior Engineer", "S2"), ("Tech Lead", "T1"),
    ("Engineering Manager", "M1"), ("VP Engineering", "M2"),
    ("Sales Executive", "S1"), ("Sales Manager", "M1"),
    ("HR Executive", "H1"), ("HR Manager", "H1"),
    ("Accountant", "A1"), ("Finance Manager", "M1"),
    ("Office Admin", "O1"),
]


class Command(BaseCommand):
    help = "Seed WorkForce 360 with demo data"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding WorkForce 360 demo data...")

        # 1. Roles
        from accounts.models import ROLES_TO_SEED
        for code, name, desc, system, staff in ROLES_TO_SEED:
            Role.objects.update_or_create(
                code=code,
                defaults={"name": name, "description": desc,
                          "is_system_role": system, "is_staff_role": staff},
            )
        self.stdout.write("  Roles seeded")

        # 2. SaaS Super Admin
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@workforce360.example",
                "first_name": "SaaS",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin.set_password("admin")
        admin.save()

        # 3. Tenant: Acme IT Services
        tenant, _ = Organization.objects.update_or_create(
            slug="acme-it",
            defaults={
                "name": "Acme IT Services",
                "legal_name": "Acme IT Services Pvt. Ltd.",
                "industry": "it",
                "contact_email": "hr@acme-it.example",
                "contact_phone": "+91 80 4567 8900",
                "address": "Brigade Gateway, Bangalore 560055",
                "country": "India",
                "currency": "INR",
                "timezone": "Asia/Kolkata",
                "trial_ends_at": dt.date.today() + dt.timedelta(days=14),
                "config": {"active_modules": [
                    "organization", "employees", "attendance", "leaves",
                    "shifts", "payroll", "tasks", "performance", "expenses",
                    "assets", "training", "compliance",
                ]},
            },
        )

        # Subscription
        sub, _ = Subscription.objects.update_or_create(
            tenant=tenant,
            defaults={
                "plan_code": "growth",
                "billing_cycle": "monthly",
                "employee_limit": 30,
                "branch_limit": 3,
                "started_at": dt.date.today() - dt.timedelta(days=180),
                "renews_at": dt.date.today() + dt.timedelta(days=15),
                "is_active": True,
                "monthly_revenue": Decimal("1499"),
            },
        )

        # Tenant settings
        TenantSettings.objects.update_or_create(
            tenant=tenant,
            defaults={
                "working_days": ["mon", "tue", "wed", "thu", "fri"],
                "weekly_off": "sat,sun",
                "work_start": dt.time(9, 30),
                "work_end": dt.time(18, 30),
                "full_day_hours": Decimal("8"),
                "half_day_hours": Decimal("4"),
            },
        )

        # Modules
        module_codes = ["organization", "employees", "attendance", "leaves",
                        "shifts", "payroll", "tasks", "performance", "expenses",
                        "assets", "training", "grievances", "compliance",
                        "documents", "contractors", "workflows", "visitors",
                        "recruitment", "billing", "notifications"]
        for code in module_codes:
            m, _ = Module.objects.get_or_create(
                code=code,
                defaults={"name": code.replace("_", " ").title()},
            )
            TenantModule.objects.get_or_create(
                tenant=tenant, module=m,
                defaults={"is_active": True},
            )
        self.stdout.write("  Tenant + modules")

        # 4. Org structure
        company, _ = Company.objects.get_or_create(
            tenant=tenant, name="Acme IT Services",
            defaults={"legal_name": tenant.legal_name, "is_head_office": True,
                      "pan": "AABCA1234D", "gst": "29AABCA1234D1Z5"},
        )

        blr, _ = Branch.objects.get_or_create(
            tenant=tenant, company=company, name="Bangalore HQ",
            defaults={
                "code": "BLR", "address": "Brigade Gateway, Bangalore",
                "city": "Bangalore", "state": "Karnataka", "pincode": "560055",
                "is_headquarters": True,
                "latitude": 12.9716, "longitude": 77.5946,
            },
        )
        mum, _ = Branch.objects.get_or_create(
            tenant=tenant, company=company, name="Mumbai Branch",
            defaults={
                "code": "MUM", "address": "Bandra Kurla Complex, Mumbai",
                "city": "Mumbai", "state": "Maharashtra", "pincode": "400051",
                "latitude": 19.0760, "longitude": 72.8777,
            },
        )

        departments = {}
        for dname in DEPARTMENTS:
            d, _ = Department.objects.get_or_create(
                tenant=tenant, name=dname,
                defaults={"branch": blr, "code": dname[:3].upper()},
            )
            departments[dname] = d

        designations = {}
        for dname, grade in DESIGNATIONS:
            d, _ = Designation.objects.get_or_create(
                tenant=tenant, name=dname,
                defaults={"grade": grade, "code": grade},
            )
            designations[dname] = d

        # Holidays for current year
        today = dt.date.today()
        for name, date in [
            ("New Year", dt.date(today.year, 1, 1)),
            ("Republic Day", dt.date(today.year, 1, 26)),
            ("Independence Day", dt.date(today.year, 8, 15)),
            ("Gandhi Jayanti", dt.date(today.year, 10, 2)),
            ("Christmas", dt.date(today.year, 12, 25)),
        ]:
            HolidayCalendar.objects.get_or_create(
                tenant=tenant, date=date, name=name,
                defaults={"branch": None},
            )

        self.stdout.write("  Org structure")

        # 5. Shifts
        shift_gen, _ = Shift.objects.get_or_create(
            tenant=tenant, code="GEN",
            defaults={"name": "General (9:30 - 18:30)", "start_time": dt.time(9, 30),
                      "end_time": dt.time(18, 30), "shift_type": "fixed",
                      "break_minutes": 60, "is_night_shift": False},
        )
        shift_night, _ = Shift.objects.get_or_create(
            tenant=tenant, code="NGT",
            defaults={"name": "Night Shift (22:00 - 06:00)", "start_time": dt.time(22, 0),
                      "end_time": dt.time(6, 0), "shift_type": "night",
                      "break_minutes": 60, "is_night_shift": True},
        )

        # 6. Users + Employees
        owner_role = Role.objects.get(code="owner")
        hr_role = Role.objects.get(code="hr_admin")
        mgr_role = Role.objects.get(code="reporting_manager")
        emp_role = Role.objects.get(code="employee")

        # Owner
        owner_user, _ = User.objects.get_or_create(
            username="owner",
            defaults={"email": "owner@acme-it.example",
                      "first_name": "Anand", "last_name": "Krishnan",
                      "role": owner_role, "tenant": tenant, "is_staff": True},
        )
        owner_user.set_password("owner123")
        owner_user.save()

        owner_emp, _ = Employee.objects.update_or_create(
            tenant=tenant, employee_code="EMP-001",
            defaults={
                "user": owner_user, "first_name": "Anand", "last_name": "Krishnan",
                "work_email": "owner@acme-it.example", "phone": "+91 99 8888 7777",
                "company": company, "branch": blr,
                "department": departments["Engineering"],
                "designation": designations["VP Engineering"],
                "employee_type": "permanent", "status": "active",
                "joining_date": dt.date(2018, 4, 1),
                "pan": "ABCPK1234E", "aadhaar": "XXXX-XXXX-1234",
                "uan": "101234567890", "pf_number": "KN/BNG/12345/000/000001",
                "bank_name": "HDFC Bank", "bank_account_name": "Anand Krishnan",
                "bank_account_number": "50100012345678", "bank_ifsc": "HDFC0001234",
            },
        )

        # HR Admin
        hr_user, _ = User.objects.get_or_create(
            username="hr",
            defaults={"email": "hr@acme-it.example",
                      "first_name": "Sneha", "last_name": "Patel",
                      "role": hr_role, "tenant": tenant, "is_staff": True},
        )
        hr_user.set_password("hr123")
        hr_user.save()

        hr_emp, _ = Employee.objects.update_or_create(
            tenant=tenant, employee_code="EMP-002",
            defaults={
                "user": hr_user, "first_name": "Sneha", "last_name": "Patel",
                "work_email": "hr@acme-it.example", "phone": "+91 99 8888 7778",
                "company": company, "branch": blr,
                "department": departments["HR"],
                "designation": designations["HR Manager"],
                "reporting_manager": owner_emp,
                "employee_type": "permanent", "status": "active",
                "joining_date": dt.date(2019, 7, 1),
                "pan": "ABCDE5678F", "aadhaar": "XXXX-XXXX-5678",
                "bank_name": "ICICI Bank", "bank_account_name": "Sneha Patel",
                "bank_account_number": "50100056789012", "bank_ifsc": "ICIC0005678",
            },
        )

        # Department head — Engineering
        eng_mgr_user, _ = User.objects.get_or_create(
            username="vikram",
            defaults={"email": "vikram@acme-it.example",
                      "first_name": "Vikram", "last_name": "Reddy",
                      "role": mgr_role, "tenant": tenant, "is_staff": True},
        )
        eng_mgr_user.set_password("vikram123")
        eng_mgr_user.save()

        eng_mgr, _ = Employee.objects.update_or_create(
            tenant=tenant, employee_code="EMP-003",
            defaults={
                "user": eng_mgr_user, "first_name": "Vikram", "last_name": "Reddy",
                "work_email": "vikram@acme-it.example", "phone": "+91 99 8888 7779",
                "company": company, "branch": blr,
                "department": departments["Engineering"],
                "designation": designations["Engineering Manager"],
                "reporting_manager": owner_emp,
                "employee_type": "permanent", "status": "active",
                "joining_date": dt.date(2018, 8, 1),
                "pan": "ABCRV1234G", "aadhaar": "XXXX-XXXX-9012",
                "bank_name": "Axis Bank", "bank_account_name": "Vikram Reddy",
                "bank_account_number": "91301000012345", "bank_ifsc": "UTIB0009130",
            },
        )

        # Seed employee sample — start at index 4 (Arjun) to avoid collision with sneha (HR)
        # Also add salary structures for owner, hr, vikram so payroll shows realistic numbers
        for emp_obj, basic in [(owner_emp, Decimal("150000")),
                               (hr_emp, Decimal("75000")),
                               (eng_mgr, Decimal("120000"))]:
            EmployeeSalaryStructure.objects.get_or_create(
                tenant=tenant, employee=emp_obj, effective_from=emp_obj.joining_date,
                defaults={"structure": None, "monthly_basic": basic},
            )

        for i in range(10):
            fname = FIRST_NAMES[i + 4]
            lname = LAST_NAMES[i + 4]
            uname = fname.lower()
            dept_name = DEPARTMENTS[i % len(DEPARTMENTS)]
            desig_name = "Software Engineer" if dept_name == "Engineering" else "Sales Executive"
            desig = designations.get(desig_name, designations["Software Engineer"])
            phone = f"+91 99 8888 {7000+i}"
            pan = f"ABCDP{i+1:04d}X"
            user, _ = User.objects.get_or_create(
                username=uname,
                defaults={"email": f"{uname}@acme-it.example",
                          "first_name": fname, "last_name": lname,
                          "role": emp_role if i > 0 else mgr_role,
                          "tenant": tenant},
            )
            user.set_password(f"{uname}123")
            user.save()

            emp, _ = Employee.objects.update_or_create(
                tenant=tenant, employee_code=f"EMP-{i+4:03d}",
                defaults={
                    "user": user, "first_name": fname, "last_name": lname,
                    "work_email": f"{uname}@acme-it.example", "phone": phone,
                    "company": company,
                    "branch": blr if i % 2 == 0 else mum,
                    "department": departments[dept_name],
                    "designation": desig,
                    "reporting_manager": eng_mgr if dept_name == "Engineering" else owner_emp,
                    "employee_type": "permanent", "status": "active",
                    "joining_date": dt.date(2020 + (i % 5), (i % 12) + 1, (i % 28) + 1),
                    "pan": pan, "aadhaar": f"XXXX-XXXX-{i+100:04d}",
                    "bank_name": "HDFC Bank",
                    "bank_account_name": f"{fname} {lname}",
                    "bank_account_number": f"5010001234{i+10:05d}",
                    "bank_ifsc": "HDFC0001234",
                },
            )
            EmploymentHistory.objects.get_or_create(
                tenant=tenant, employee=emp, event_type="joined",
                effective_date=emp.joining_date,
                defaults={"to_value": f"{emp.department.name} / {emp.designation.name}"},
            )

            # Shift assignment
            ShiftAssignment.objects.get_or_create(
                tenant=tenant, employee=emp,
                defaults={"shift": shift_gen, "effective_from": emp.joining_date,
                          "weekly_off": "sat,sun"},
            )

            # Salary structure
            ess, _ = EmployeeSalaryStructure.objects.get_or_create(
                tenant=tenant, employee=emp, effective_from=emp.joining_date,
                defaults={
                    "structure": None,
                    "monthly_basic": Decimal(35000 + (i * 2500)),
                },
            )

        self.stdout.write(f"  Employees ({Employee.objects.filter(tenant=tenant).count()})")

        # 7. Leave types
        leave_types_data = [
            ("Casual Leave", "CL", "paid", 12, "#0d6efd"),
            ("Sick Leave", "SL", "paid", 12, "#dc2626"),
            ("Earned Leave", "EL", "paid", 15, "#198754"),
            ("Maternity Leave", "ML", "special", 84, "#facc15"),
            ("Paternity Leave", "PL", "special", 5, "#a855f7"),
            ("Compensatory Off", "CO", "paid", 12, "#0891b2"),
            ("Unpaid Leave", "UL", "unpaid", 0, "#6b7280"),
        ]
        for name, code, cat, mx, color in leave_types_data:
            lt, _ = LeaveType.objects.get_or_create(
                tenant=tenant, code=code,
                defaults={"name": name, "category": cat, "is_paid": cat != "unpaid",
                          "max_per_year": mx, "color": color,
                          "encashable": cat == "paid" and code == "EL"},
            )

        # Leave balances for current year
        for emp in Employee.objects.filter(tenant=tenant):
            for lt in LeaveType.objects.filter(tenant=tenant):
                LeaveBalance.objects.get_or_create(
                    tenant=tenant, employee=emp, leave_type=lt, year=today.year,
                    defaults={"opening": lt.max_per_year, "accrued": 0, "used": 0},
                )

        self.stdout.write("  Leave types & balances")

        # 8. Attendance for last 20 working days for first 8 employees
        emps = list(Employee.objects.filter(tenant=tenant)[:8])
        tz = timezone.get_current_timezone()
        for offset in range(0, 25):
            day = today - dt.timedelta(days=offset)
            if day.weekday() >= 5:
                continue  # skip weekends
            for emp in emps:
                status = random.choices(
                    ["present", "present", "present", "present", "late", "wfh"],
                    weights=[5, 4, 3, 2, 1, 1],
                )[0]
                check_in_dt = timezone.make_aware(dt.datetime.combine(day, dt.time(9, 30)), tz)
                if status == "late":
                    check_in_dt = timezone.make_aware(dt.datetime.combine(day, dt.time(10, 15)), tz)
                check_out_dt = timezone.make_aware(dt.datetime.combine(day, dt.time(18, 30)), tz)
                Attendance.objects.update_or_create(
                    tenant=tenant, employee=emp, date=day,
                    defaults={
                        "check_in": check_in_dt,
                        "check_out": check_out_dt,
                        "worked_hours": Decimal("8.5"),
                        "status": status,
                        "late_minutes": 45 if status == "late" else 0,
                    },
                )
        self.stdout.write("  Attendance seeded (last 20 working days, tz-aware)")

        # 9. Salary structure
        sal_struct, _ = SalaryStructure.objects.get_or_create(
            tenant=tenant, name="Standard India IT",
            defaults={"is_default": True, "description": "Standard salary structure for IT services"},
        )

        # 10. Run this month's payroll (matches the attendance we just seeded)
        from core.utils import month_range
        first, last = month_range(today)
        run_obj, _ = PayrollRun.objects.get_or_create(
            tenant=tenant, name=f"Payroll {first.strftime('%b %Y')}",
            defaults={
                "pay_period_start": first,
                "pay_period_end": last,
                "pay_date": last + dt.timedelta(days=5),
                "branch": None,
            },
        )
        if run_obj.total_employees == 0:
            run_payroll(run_obj, processed_by=hr_user)
        self.stdout.write(f"  Payroll run: {run_obj.total_employees} employees, net Rs.{run_obj.total_net}")

        # 11. Projects & Tasks
        proj, _ = Project.objects.get_or_create(
            tenant=tenant, code="WFP",
            defaults={
                "name": "WorkForce Platform Migration",
                "description": "Migration of internal HR systems to WorkForce 360",
                "client": "Internal",
                "start_date": today - dt.timedelta(days=60),
                "end_date": today + dt.timedelta(days=90),
                "manager": eng_mgr,
                "status": "in_progress",
                "progress_percent": 35,
            },
        )
        task_data = [
            ("Set up attendance policy", "todo", "high", 7),
            ("Configure leave accrual rules", "in_progress", "medium", 5),
            ("Roll out payroll templates", "done", "high", 14),
            ("Onboard Mumbai branch", "todo", "medium", 10),
            ("Integrate biometric device", "backlog", "low", 30),
        ]
        for title, status, priority, due_offset in task_data:
            Task.objects.get_or_create(
                tenant=tenant, title=title,
                defaults={
                    "project": proj,
                    "assigned_to": random.choice(emps[3:]),
                    "priority": priority, "status": status,
                    "due_date": today + dt.timedelta(days=due_offset),
                    "estimated_hours": Decimal("8"),
                },
            )
        self.stdout.write("  Projects & tasks")

        # 12. Expense categories
        for name, code in [("Travel", "TRV"), ("Food", "FOOD"), ("Office Supplies", "OFC"),
                           ("Internet", "NET"), ("Medical", "MED")]:
            ExpenseCategory.objects.get_or_create(
                tenant=tenant, code=code,
                defaults={"name": name},
            )

        # 13. Workflows
        leave_wf, _ = Workflow.objects.get_or_create(
            tenant=tenant, entity_type="leave", name="Leave Approval",
            defaults={"is_active": True, "is_default": True,
                      "description": "Employee -> Reporting Manager -> HR Admin"},
        )
        if leave_wf.steps.count() == 0:
            step1 = ApprovalStep.objects.create(
                tenant=tenant, workflow=leave_wf, order=1, name="Manager Approval",
                approver_selector="reporting_manager",
            )
            step2 = ApprovalStep.objects.create(
                tenant=tenant, workflow=leave_wf, order=2, name="HR Approval",
                approver_selector="role", approver_role=hr_role, is_final=True,
            )
        self.stdout.write("  Workflows")

        # 14. Pending leave application
        if emps:
            app, _ = LeaveApplication.objects.get_or_create(
                tenant=tenant, employee=emps[3],
                leave_type=LeaveType.objects.get(tenant=tenant, code="CL"),
                from_date=today + dt.timedelta(days=7),
                defaults={
                    "to_date": today + dt.timedelta(days=8),
                    "days": Decimal("2"),
                    "reason": "Personal work",
                    "status": "pending",
                },
            )
        self.stdout.write("  Leave application pending approval")

        self.stdout.write(self.style.SUCCESS("\nDone."))
        self.stdout.write("\nDemo credentials:")
        self.stdout.write("  Super Admin:  admin / admin")
        self.stdout.write("  Org Owner:    owner / owner123")
        self.stdout.write("  HR Admin:     hr / hr123")
        self.stdout.write("  Eng Manager:  vikram / vikram123")
        self.stdout.write("  Employees:    arjun / arjun123, anita / anita123 (first_name / first_name123)")
        self.stdout.write("\nLog in at: /accounts/login/?demo=1")
