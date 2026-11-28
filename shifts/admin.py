from django.contrib import admin

from .models import Shift, ShiftAssignment, Roster, RosterEntry


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "shift_type", "start_time", "end_time", "is_night_shift")
    list_filter = ("shift_type", "is_night_shift")


@admin.register(ShiftAssignment)
class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ("employee", "shift", "effective_from", "effective_to", "weekly_off")
    list_filter = ("shift",)


@admin.register(Roster)
class RosterAdmin(admin.ModelAdmin):
    list_display = ("name", "branch", "department", "start_date", "end_date")


@admin.register(RosterEntry)
class RosterEntryAdmin(admin.ModelAdmin):
    list_display = ("roster", "employee", "date", "shift", "is_week_off")
    list_filter = ("is_week_off",)
    date_hierarchy = "date"
