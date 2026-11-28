from django.urls import path
from . import views

app_name = "grievances"

urlpatterns = [
    path("", views.GrievanceListView.as_view(), name="index"),
    path("create/", views.GrievanceCreateView.as_view(), name="create"),
    path("export/", views.export_grievances, name="export"),
    path("<int:pk>/", views.GrievanceDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.GrievanceUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.GrievanceDeleteView.as_view(), name="delete"),
]
