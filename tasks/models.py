"""Task & work management."""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Project(TenantOwnedModel):
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    client = models.CharField(max_length=160, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    manager = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="managed_projects",
    )
    status = models.CharField(max_length=20, default="planning")
    progress_percent = models.PositiveIntegerField(default=0)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("tenant", "code")

    def __str__(self):
        return self.name


class Task(TenantOwnedModel):
    PRIORITY = [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("urgent", "Urgent")]
    STATUS = [
        ("backlog", "Backlog"), ("todo", "To Do"), ("in_progress", "In Progress"),
        ("review", "In Review"), ("done", "Done"), ("blocked", "Blocked"),
        ("cancelled", "Cancelled"),
    ]

    title = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    project = models.ForeignKey(
        Project, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks",
    )
    assigned_to = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_tasks",
    )
    assigned_by = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="delegated_tasks",
    )
    department = models.ForeignKey(
        "organization.Department", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="tasks",
    )
    priority = models.CharField(max_length=10, choices=PRIORITY, default="medium")
    status = models.CharField(max_length=14, choices=STATUS, default="todo", db_index=True)
    due_date = models.DateField(null=True, blank=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    estimated_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    actual_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    progress_percent = models.PositiveIntegerField(default=0)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subtasks",
    )

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "due_date"])]

    def __str__(self):
        return self.title


class TaskComment(TimeStampedModel):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    body = models.TextField()

    class Meta:
        ordering = ["created_at"]


class TaskAttachment(TenantOwnedModel):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="tasks/")
    uploaded_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    objects = TenantManager()


class Timesheet(TenantOwnedModel):
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="timesheets")
    task = models.ForeignKey(Task, on_delete=models.SET_NULL, null=True, blank=True, related_name="timesheets")
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name="timesheets")
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    notes = models.TextField(blank=True)
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "employee", "date", "task")
        ordering = ["-date"]
