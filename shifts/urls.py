from django.urls import path
from . import views

app_name = "shifts"

urlpatterns = [
    path("", views.ShiftListView.as_view(), name="index"),
    path("create/", views.ShiftCreateView.as_view(), name="create"),
    path("export/", views.export_shifts, name="export"),
    path("<int:pk>/", views.ShiftDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ShiftUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.ShiftDeleteView.as_view(), name="delete"),
]
