from django.urls import path
from . import views

app_name = "billing"

urlpatterns = [
    path("", views.PlansView.as_view(), name="plans"),
    path("invoices/", views.InvoicesView.as_view(), name="invoices"),
    path("subscribe/<str:plan_code>/", views.SubscribeView.as_view(), name="subscribe"),
    path("suspended/", views.SubscriptionSuspendedView.as_view(), name="suspended"),
]
