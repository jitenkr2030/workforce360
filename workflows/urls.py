from django.urls import path
from . import views

app_name = "workflows"

urlpatterns = [
    path("", views.WorkflowIndexView.as_view(), name="index"),
    path("create/", views.WorkflowCreateView.as_view(), name="create"),
    path("<int:pk>/", views.WorkflowDetailView.as_view(), name="detail"),
    path("<int:workflow_pk>/steps/add/", views.StepCreateView.as_view(), name="step_add"),
    path("approval/<int:pk>/", views.ApprovalRequestDetailView.as_view(), name="approval_detail"),
    path("approval/<int:pk>/decide/", views.ApprovalDecideView.as_view(), name="approval_decide"),
]
