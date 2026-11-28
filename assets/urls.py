from django.urls import path
from . import views

app_name = "assets"

urlpatterns = [
    path("", views.AssetListView.as_view(), name="index"),
    path("create/", views.AssetCreateView.as_view(), name="create"),
    path("export/", views.export_assets, name="export"),
    path("<int:pk>/", views.AssetDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.AssetUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.AssetDeleteView.as_view(), name="delete"),
]
