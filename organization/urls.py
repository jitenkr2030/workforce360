from django.urls import path
from . import views

app_name = "organization"

urlpatterns = [
    path("", views.OrganizationIndexView.as_view(), name="index"),
]
