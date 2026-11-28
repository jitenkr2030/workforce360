from django.contrib import admin
from .models import DocumentTemplate, GeneratedDocument, DocumentExpiry


@admin.register(DocumentTemplate)
class DocumentTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    list_filter = ("is_active",)


@admin.register(GeneratedDocument)
class GeneratedDocumentAdmin(admin.ModelAdmin):
    list_display = ("employee", "name", "template", "generated_by", "generated_at")


@admin.register(DocumentExpiry)
class DocumentExpiryAdmin(admin.ModelAdmin):
    list_display = ("document", "expires_at", "reminded")
    list_filter = ("reminded",)
