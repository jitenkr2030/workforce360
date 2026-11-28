from django.urls import path
from . import views

app_name = "ai"

urlpatterns = [
    path("", views.AIAssistantView.as_view(), name="index"),
    path("ask/", views.AskView.as_view(), name="ask"),
    path("anomalies/", views.AnomaliesView.as_view(), name="anomalies"),
    path("report/", views.ReportGeneratorView.as_view(), name="report"),
]
