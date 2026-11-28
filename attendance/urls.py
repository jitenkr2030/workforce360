from django.urls import path
from . import views

app_name = "attendance"

urlpatterns = [
    path("", views.AttendanceIndexView.as_view(), name="index"),
    path("punch/", views.PunchView.as_view(), name="punch"),
]
