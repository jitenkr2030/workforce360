from django.contrib import admin
from .models import AssetCategory, Asset, AssetAssignment, AssetMaintenance


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code")


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_tag", "name", "category", "status", "branch")
    list_filter = ("status", "category", "branch")
    search_fields = ("name", "asset_tag", "serial_number")


@admin.register(AssetAssignment)
class AssetAssignmentAdmin(admin.ModelAdmin):
    list_display = ("asset", "employee", "assigned_at", "returned_at")


@admin.register(AssetMaintenance)
class AssetMaintenanceAdmin(admin.ModelAdmin):
    list_display = ("asset", "description", "cost", "start_date", "end_date")
