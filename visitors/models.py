"""Visitor & office administration."""
from django.db import models
from core.models import TenantOwnedModel
from core.managers import TenantManager


class MeetingRoom(TenantOwnedModel):
    name = models.CharField(max_length=80)
    capacity = models.PositiveIntegerField(default=10)
    branch = models.ForeignKey("organization.Branch", on_delete=models.CASCADE, related_name="meeting_rooms")
    has_projector = models.BooleanField(default=False)
    has_video_conferencing = models.BooleanField(default=False)

    objects = TenantManager()


class Visitor(TenantOwnedModel):
    name = models.CharField(max_length=160)
    company = models.CharField(max_length=160, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    purpose = models.CharField(max_length=200)
    host = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="visitors")
    branch = models.ForeignKey("organization.Branch", on_delete=models.CASCADE, related_name="visitors")
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-check_in"]


class RoomBooking(TenantOwnedModel):
    room = models.ForeignKey(MeetingRoom, on_delete=models.CASCADE, related_name="bookings")
    booked_by = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="room_bookings")
    title = models.CharField(max_length=200)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    attendees_count = models.PositiveIntegerField(default=1)

    objects = TenantManager()


class FacilityRequest(TenantOwnedModel):
    TYPE = [("housekeeping", "Housekeeping"), ("stationery", "Stationery"),
            ("maintenance", "Maintenance"), ("it", "IT Support"),
            ("catering", "Catering"), ("other", "Other")]
    STATUS = [("open", "Open"), ("in_progress", "In Progress"), ("done", "Done"), ("cancelled", "Cancelled")]
    requested_by = models.ForeignKey("employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    request_type = models.CharField(max_length=20, choices=TYPE, default="housekeeping")
    description = models.TextField()
    status = models.CharField(max_length=14, choices=STATUS, default="open")
    branch = models.ForeignKey("organization.Branch", on_delete=models.CASCADE, related_name="facility_requests")
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]


class GatePass(TenantOwnedModel):
    STATUS = [("requested", "Requested"), ("approved", "Approved"), ("rejected", "Rejected"), ("used", "Used")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="gate_passes")
    item_description = models.TextField()
    out_at = models.DateTimeField()
    expected_return = models.DateTimeField(null=True, blank=True)
    actual_return = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=14, choices=STATUS, default="requested")
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    objects = TenantManager()
