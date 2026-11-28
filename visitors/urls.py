from django.urls import path
from . import views

app_name = "visitors"

urlpatterns = [
    path("", views.VisitorListView.as_view(), name="index"),
    path("create/", views.VisitorCreateView.as_view(), name="create"),
    path("export/", views.export_visitors, name="export"),
    path("<int:pk>/", views.VisitorDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.VisitorUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.VisitorDeleteView.as_view(), name="delete"),
]
