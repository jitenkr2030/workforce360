from django.urls import path
from . import views

app_name = "documents"

urlpatterns = [
    path("", views.DocumentTemplateListView.as_view(), name="index"),
    path("create/", views.DocumentTemplateCreateView.as_view(), name="create"),
    path("export/", views.export_documents, name="export"),
    path("<int:pk>/", views.DocumentTemplateDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.DocumentTemplateUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.DocumentTemplateDeleteView.as_view(), name="delete"),
]
