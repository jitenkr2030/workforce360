from django.contrib import admin
from .models import MeetingRoom, Visitor, RoomBooking, FacilityRequest, GatePass


@admin.register(MeetingRoom)
class MeetingRoomAdmin(admin.ModelAdmin):
    list_display = ("name", "branch", "capacity", "has_projector")


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "host", "branch", "check_in", "check_out")
    list_filter = ("branch",)


@admin.register(RoomBooking)
class RoomBookingAdmin(admin.ModelAdmin):
    list_display = ("room", "title", "booked_by", "start_at", "end_at")


@admin.register(FacilityRequest)
class FacilityRequestAdmin(admin.ModelAdmin):
    list_display = ("request_type", "status", "requested_by", "branch", "created_at")
    list_filter = ("status", "request_type")


@admin.register(GatePass)
class GatePassAdmin(admin.ModelAdmin):
    list_display = ("employee", "out_at", "expected_return", "actual_return", "status")
    list_filter = ("status",)
