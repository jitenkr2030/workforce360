from django.urls import path
from . import views

app_name = "performance"

urlpatterns = [
    path("", views.PerformanceIndexView.as_view(), name="index"),
    path("kpi/create/", views.KPICreateView.as_view(), name="kpi_create"),
    path("review/create/", views.ReviewCreateView.as_view(), name="review_create"),
    path("review/<int:pk>/", views.ReviewDetailView.as_view(), name="review_detail"),
]
