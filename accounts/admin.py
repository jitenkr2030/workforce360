from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User, Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_staff_role", "is_system_role")
    list_filter = ("is_staff_role", "is_system_role")
    search_fields = ("code", "name")
    ordering = ("name",)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "tenant", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("WorkForce 360", {"fields": ("role", "phone", "avatar", "tenant", "last_visited")}),
    )
    autocomplete_fields = ("role", "tenant")
