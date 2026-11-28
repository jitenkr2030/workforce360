# WorkForce 360 v2 — Multi-Sector Office Staff Management SaaS

> One platform. Every sector. Complete workforce management.
> **v2 adds full CRUD UIs for all modules, workflow integration, reports, AI assistant, API, Celery tasks, employee lifecycle workflows.**

## What's New in v2

### ✅ Previously built (v1)
29 Django apps · 105 models · 646 URL endpoints. Multi-tenant SaaS with 5 role-based dashboards, Indian statutory payroll, leave & expense flows, billing, portal.

### 🆕 Added in v2

1. **Workflow engine fully wired** — Submitting a leave now triggers an `ApprovalRequest` through the configured workflow. Managers approve via the workflow UI; status updates propagate back to the leave entity automatically. Same wiring for expenses, advances, reimbursements.

2. **CRUD UIs for ALL scaffolded modules** — shifts, performance (KPIs + reviews), assets, training, grievances, visitors, documents, compliance, contractors now have list/create/detail/edit/delete pages.

3. **Communication module** (`/communication/`) — Company-wide announcements, department/branch-scoped notices, in-app messaging with inbox & compose, policy acknowledgements.

4. **AI HR Assistant** (`/ai/`) — Rule-based policy Q&A covering 15+ topics (CL, SL, EL, PF, ESI, TDS, PT, attendance, probation, resignation, expenses, salary advance, WFH, overtime, maternity/paternity). Anomaly detection for attendance, payroll, and turnover risk indicators. Natural-language report generation.

5. **Reports module** (`/reports/`) — 8 reports with HTML view + CSV export:
   - Employee Headcount
   - Attendance Summary
   - Leave Analytics
   - Payroll Expenditure
   - Employee Turnover
   - Expense Analysis
   - Recruitment Pipeline
   - Overtime Report
   - Every report supports `?format=csv` for export.

6. **Employee Lifecycle workflows** (`/employees/lifecycle/`):
   - **Probation review** — schedule reviews, confirm/extend/terminate with one click
   - **Transfer requests** — request transfer between branches/departments, approve/reject
   - **Resignation** — submit notice, accept/reject, auto-initiate exit clearance + full-and-final settlement
   - **Exit clearance** — checklist of asset return, knowledge transfer, dues
   - **Full-and-final settlement** — unpaid salary, bonus, leave encashment, gratuity, recoveries

7. **Salary Advance & Reimbursement UI** (`/payroll/extras/`) — request, list, track status.

8. **DRF API** (`/api/v1/`) — REST endpoints for employees, departments, branches, attendance, leave types, leave applications, payslips, tasks. All tenant-scoped with `/me/` action for current user profile.

9. **Celery tasks** (`core/tasks.py`):
   - `send_daily_reminders` — document expiry, licence expiry, approval-overdue alerts
   - `send_monthly_payroll_reminder` — 25th of each month, notify HR
   - `generate_monthly_attendance` — auto-close open attendance on the 1st

10. **PWA** — manifest.json + theme-color meta tag, installable on mobile.

11. **Custom template tags** (`core/templatetags/wf360_tags.py`) — `get_item`, `get_attr`, `currency`, `status_class`.

12. **Reusable CRUD utilities** (`core/crud.py`) — `TenantScopedCRUDMixin`, `export_queryset_csv`, generic list/form/confirm_delete templates.

13. **Bug fixes**:
    - Seed script no longer collides on username `sneha` (HR vs employee).
    - Attendance seeding is now timezone-aware (no `RuntimeWarning`).
    - Owner, HR, and Engineering Manager now have proper salary structures.
    - `full_name` property works correctly in reports (synthesized in queries).

## Verified

- **80 URL endpoints tested** with the HR role: all return 200/301/302 — 0 errors.
- AI assistant returns policy answers via POST `/ai/ask/`.
- DRF API `/api/v1/employees/me/` returns the current user's profile JSON.
- CSV export `/reports/headcount/?format=csv` produces valid CSV.
- VLM visual check confirms Reports grid, AI Assistant UI, Workflows page, Communication page, Lifecycle page all render cleanly.

## Project metrics (v2)

| Metric             | v1     | v2     |
|--------------------|-------:|-------:|
| Django apps        | 29     | 32     |
| Models             | 105    | 117    |
| URL endpoints      | 646    | ~770   |
| Templates          | 49     | 70+    |
| Modules with UI    | 13     | 25     |
| Reports            | 0      | 8 + CSV|
| API endpoints      | 0      | 16+    |
| Celery tasks       | 0      | 3      |

## Quick start

```bash
pip install -r requirements.txt   # now includes Pillow
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
# open http://127.0.0.1:8000/accounts/login/?demo=1
```

## Demo credentials

| Role             | Username | Password    |
|------------------|----------|-------------|
| SaaS Super Admin | `admin`  | `admin`     |
| Org Owner        | `owner`  | `owner123`  |
| HR Admin         | `hr`     | `hr123`     |
| Eng. Manager     | `vikram` | `vikram123` |
| Employee         | `arjun`  | `arjun123`  |

## Smoke test

```bash
python /home/z/my-project/scripts/smoke_test_v2.py
```

Walks 80 URLs across HR and Employee roles, reports status codes. **0 errors expected.**

## Architecture overview

```
workforce360/
├── core/                # Multi-tenant base, middleware, RBAC, audit, CRUD mixin, API, Celery tasks
│   ├── crud.py          # TenantScopedCRUDMixin + export_queryset_csv
│   ├── api.py           # DRF serializers + viewsets
│   ├── api_urls.py      # /api/v1/ router
│   ├── tasks.py         # Celery tasks (reminders, monthly closing)
│   └── templatetags/    # wf360_tags (get_item, get_attr, currency)
├── accounts/            # User, Role (15 seeded roles)
├── tenants/             # Organization, Subscription, TenantSettings
├── organization/        # Company, Branch, Department, Designation
├── employees/           # Employee + lifecycle_models (Probation, Transfer, Resignation, Exit, Settlement)
│   ├── lifecycle_views.py
│   └── lifecycle_models.py
├── attendance/          # Attendance, PunchRecord, Regularization
├── leaves/              # LeaveType, Balance, Application (workflow-wired)
├── shifts/              # Shift, ShiftAssignment, Roster (full CRUD)
├── payroll/             # PayrollRun, Payslip, SalaryAdvance, Reimbursement
│   ├── services.py      # Indian statutory payroll calculation
│   └── extras_views.py  # Advance + reimbursement UI
├── tasks/               # Project, Task, Timesheet
├── performance/         # KPI, ReviewCycle, Review, Feedback (full CRUD)
├── expenses/            # ExpenseClaim (workflow-wired)
├── assets/              # Asset, AssetAssignment (full CRUD)
├── training/            # Course, TrainingSession (full CRUD)
├── grievances/          # Grievance, DisciplinaryCase (full CRUD)
├── visitors/            # Visitor, MeetingRoom (full CRUD)
├── documents/           # DocumentTemplate (full CRUD)
├── compliance/          # ComplianceRule (full CRUD)
├── contractors/         # Contractor (full CRUD)
├── workflows/           # Workflow, ApprovalStep, ApprovalRequest + services.py
│   └── services.py      # Entity registry, start_workflow, finalize_approval
├── communication/       # Announcement, Message, PolicyAcknowledgement (NEW)
├── ai/                  # Rule-based HR assistant (NEW)
│   └── engine.py        # Q&A, anomaly detection, turnover risk, NL reports
├── reports/             # 8 reports + CSV export (NEW)
├── notifications/       # Notification, EmailLog, SMSLog
├── billing/             # Plan, Payment, Invoice
├── dashboard/           # 5 role-based dashboards
├── portal/              # Employee self-service
├── templates/           # 70+ templates
├── static/
│   ├── css/app.css
│   └── manifest.json    # PWA
├── scripts/build_crud.py    # CRUD generator
├── requirements.txt
├── Dockerfile
└── README.md
```

## Roadmap (still pending)

- [ ] LLM-powered AI assistant (swap `ai/engine.py:answer_question` for an LLM call)
- [ ] Biometric device integration (WebSockets)
- [ ] WhatsApp Business API
- [ ] Payment gateway (Razorpay/Stripe)
- [ ] Custom report builder (drag-and-drop)
- [ ] PDF export for reports (currently CSV only)
- [ ] Multi-language i18n
- [ ] White-label branding per tenant
- [ ] Meeting room booking calendar UI
- [ ] Training calendar & assessments UI
- [ ] Asset allocation workflow with approval chain
- [ ] Background verification tracking for recruitment
- [ ] Digital joining forms & onboarding checklist
- [ ] Document template engine (generate offer letters from templates)
- [ ] License expiry alert cron (Celery beat schedule)

## License

Proprietary — © 2026 WorkForce 360.
