from django.urls import path
from . import views

app_name = "recruitment"

urlpatterns = [
    path("", views.RecruitmentIndexView.as_view(), name="index"),
    path("create/", views.JobCreateView.as_view(), name="create"),
]
