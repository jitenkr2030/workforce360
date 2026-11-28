from django.contrib import admin

from .models import Project, Task, TaskComment, TaskAttachment, Timesheet


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "manager", "status", "progress_percent")
    list_filter = ("status",)
    search_fields = ("name", "code", "client")


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "assigned_to", "project", "priority", "status", "due_date")
    list_filter = ("status", "priority")
    date_hierarchy = "due_date"
    search_fields = ("title",)


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ("task", "author", "created_at")


@admin.register(Timesheet)
class TimesheetAdmin(admin.ModelAdmin):
    list_display = ("employee", "task", "project", "date", "hours", "approved_at")
    list_filter = ("date",)
    date_hierarchy = "date"
