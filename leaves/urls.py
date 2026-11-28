from django.urls import path
from . import views

app_name = "leaves"

urlpatterns = [
    path("", views.LeaveIndexView.as_view(), name="index"),
    path("create/", views.LeaveCreateView.as_view(), name="create"),
    path("<int:pk>/approve/", views.LeaveApproveView.as_view(), name="approve"),
]
