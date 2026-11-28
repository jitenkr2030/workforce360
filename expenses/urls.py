from django.urls import path
from . import views

app_name = "expenses"

urlpatterns = [
    path("", views.ExpensesIndexView.as_view(), name="index"),
    path("create/", views.ExpenseCreateView.as_view(), name="create"),
]
