from django.urls import path
from . import views
from .lifecycle_views import (
    LifecycleIndexView, ProbationReviewCreateView, ConfirmProbationView,
    TransferCreateView, ApproveTransferView,
    ResignationCreateView, AcceptResignationView,
)

app_name = "employees"

urlpatterns = [
    path("", views.EmployeeListView.as_view(), name="index"),
    path("create/", views.EmployeeCreateView.as_view(), name="create"),
    path("<int:pk>/", views.EmployeeDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.EmployeeUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.EmployeeDeleteView.as_view(), name="delete"),
    # Lifecycle
    path("lifecycle/", LifecycleIndexView.as_view(), name="lifecycle"),
    path("lifecycle/probation/add/", ProbationReviewCreateView.as_view(), name="probation_add"),
    path("lifecycle/probation/<int:pk>/confirm/", ConfirmProbationView.as_view(), name="probation_confirm"),
    path("lifecycle/transfer/add/", TransferCreateView.as_view(), name="transfer_add"),
    path("lifecycle/transfer/<int:pk>/decide/", ApproveTransferView.as_view(), name="transfer_decide"),
    path("lifecycle/resignation/add/", ResignationCreateView.as_view(), name="resignation_add"),
    path("lifecycle/resignation/<int:pk>/decide/", AcceptResignationView.as_view(), name="resignation_decide"),
]
