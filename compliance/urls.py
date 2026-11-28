from django.urls import path
from . import views

app_name = "compliance"

urlpatterns = [
    path("", views.ComplianceRuleListView.as_view(), name="index"),
    path("create/", views.ComplianceRuleCreateView.as_view(), name="create"),
    path("export/", views.export_compliance, name="export"),
    path("<int:pk>/", views.ComplianceRuleDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ComplianceRuleUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.ComplianceRuleDeleteView.as_view(), name="delete"),
]
