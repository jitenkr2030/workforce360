from django.urls import path
from . import views

app_name = "communication"

urlpatterns = [
    path("", views.CommunicationIndexView.as_view(), name="index"),
    path("create/", views.AnnouncementCreateView.as_view(), name="create"),
    path("<int:pk>/", views.AnnouncementDetailView.as_view(), name="detail"),
    path("inbox/", views.InboxView.as_view(), name="inbox"),
    path("compose/", views.ComposeView.as_view(), name="compose"),
]
