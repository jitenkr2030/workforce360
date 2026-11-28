"""
Employees: Employee + EmploymentHistory + EmployeeDocument.

The Employee profile is the heart of the platform. It carries personal,
professional, contact and statutory information and links to the User account
that the employee uses to log in.
"""
from django.conf import settings
from django.db import models

from core.models import TenantOwnedModel, SoftDeleteModel
from core.managers import TenantManager
from core.utils import generate_code

GENDER_CHOICES = [("m", "Male"), ("f", "Female"), ("o", "Other")]
EMPLOYEE_TYPE_CHOICES = [
    ("permanent", "Permanent"),
    ("probation", "Probation"),
    ("contract", "Contract"),
    ("temporary", "Temporary"),
    ("intern", "Intern"),
    ("consultant", "Consultant"),
]
EMPLOYMENT_STATUS_CHOICES = [
    ("active", "Active"),
    ("on_leave", "On Leave"),
    ("suspended", "Suspended"),
    ("notice", "Notice Period"),
    ("resigned", "Resigned"),
    ("terminated", "Terminated"),
    ("inactive", "Inactive"),
]


class Employee(TenantOwnedModel, SoftDeleteModel):
    """The employee record. Has a 1:1 link to accounts.User when they log in."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="employee_profile",
    )

    # Identification
    employee_code = models.CharField(max_length=40, db_index=True)
    biometric_id = models.CharField(max_length=80, blank=True)

    # Personal
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=2, choices=GENDER_CHOICES, blank=True)
    marital_status = models.CharField(max_length=20, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    nationality = models.CharField(max_length=80, default="Indian")
    religion = models.CharField(max_length=80, blank=True)
    category = models.CharField(max_length=40, blank=True)

    # Contact
    personal_email = models.EmailField(blank=True)
    work_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    emergency_contact_relation = models.CharField(max_length=40, blank=True)

    # Address
    present_address = models.TextField(blank=True)
    permanent_address = models.TextField(blank=True)

    # Organisation
    company = models.ForeignKey(
        "organization.Company", on_delete=models.PROTECT, related_name="employees",
    )
    branch = models.ForeignKey(
        "organization.Branch", on_delete=models.PROTECT, related_name="employees",
    )
    department = models.ForeignKey(
        "organization.Department", on_delete=models.PROTECT, related_name="employees",
    )
    designation = models.ForeignKey(
        "organization.Designation", on_delete=models.PROTECT, related_name="employees",
    )
    cost_centre = models.ForeignKey(
        "organization.CostCentre", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="employees",
    )
    reporting_manager = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="direct_reports",
    )

    # Employment
    employee_type = models.CharField(
        max_length=20, choices=EMPLOYEE_TYPE_CHOICES, default="permanent",
    )
    status = models.CharField(
        max_length=20, choices=EMPLOYMENT_STATUS_CHOICES, default="active", db_index=True,
    )
    joining_date = models.DateField()
    confirmation_date = models.DateField(null=True, blank=True)
    probation_end_date = models.DateField(null=True, blank=True)
    exit_date = models.DateField(null=True, blank=True)
    exit_reason = models.CharField(max_length=200, blank=True)
    exit_notes = models.TextField(blank=True)

    # Statutory
    pan = models.CharField(max_length=20, blank=True)
    aadhaar = models.CharField(max_length=20, blank=True)
    uan = models.CharField(max_length=20, blank=True)        # PF Universal Account Number
    pf_number = models.CharField(max_length=40, blank=True)
    esi_number = models.CharField(max_length=40, blank=True)
    bank_account_name = models.CharField(max_length=160, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    bank_ifsc = models.CharField(max_length=20, blank=True)
    bank_name = models.CharField(max_length=80, blank=True)

    # Profile picture
    avatar = models.ImageField(upload_to="employees/avatars/", blank=True, null=True)

    objects = TenantManager()

    class Meta:
        ordering = ["employee_code"]
        unique_together = ("tenant", "employee_code")
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["branch", "department"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.employee_code})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def display_name(self):
        return self.full_name

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def tenure_years(self):
        if not self.joining_date:
            return 0
        from datetime import date
        today = date.today()
        return round((today - self.joining_date).days / 365.25, 1)

    @property
    def is_active_employee(self):
        return self.status == "active" and self.is_active


class EmploymentHistory(TenantOwnedModel):
    """Promotions, transfers, role changes — append-only."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="history")
    event_type = models.CharField(max_length=40)
    effective_date = models.DateField(db_index=True)
    from_value = models.CharField(max_length=200, blank=True)
    to_value = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    reference = models.CharField(max_length=120, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-effective_date"]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.event_type} ({self.effective_date})"


class EmployeeDocument(TenantOwnedModel):
    """Uploaded document attached to an employee."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=160)
    document_type = models.CharField(max_length=60)
    file = models.FileField(upload_to="employees/documents/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.name}"


class Skill(TenantOwnedModel):
    """Skills catalog per tenant."""
    name = models.CharField(max_length=80)
    category = models.CharField(max_length=80, blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name


class EmployeeSkill(TenantOwnedModel):
    """Skill assignment with proficiency level."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="+")
    proficiency = models.CharField(
        max_length=20, choices=[
            ("beginner", "Beginner"),
            ("intermediate", "Intermediate"),
            ("advanced", "Advanced"),
            ("expert", "Expert"),
        ], default="intermediate",
    )
    certified = models.BooleanField(default=False)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "employee", "skill")

    def __str__(self):
        return f"{self.employee.employee_code} — {self.skill.name}"


class Education(TenantOwnedModel):
    """Qualifications."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="education")
    degree = models.CharField(max_length=120)
    institution = models.CharField(max_length=160)
    year_of_passing = models.PositiveIntegerField(null=True, blank=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    specialization = models.CharField(max_length=120, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-year_of_passing"]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.degree}"


class PreviousEmployment(TenantOwnedModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="previous_employments")
    employer = models.CharField(max_length=160)
    designation = models.CharField(max_length=120)
    from_date = models.DateField()
    to_date = models.DateField()
    reason_for_leaving = models.CharField(max_length=200, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-to_date"]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.employer}"


# Lifecycle models (probation, transfer, resignation, exit, settlement) — imported here
# so Django's model loader discovers them.
from .lifecycle_models import (  # noqa: E402,F401
    ProbationReview, TransferRequest, ResignationRequest,
    ExitClearance, FullAndFinalSettlement,
)
