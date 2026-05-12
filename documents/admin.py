from django.contrib import admin
from .models import DocumentTemplate, Signature, Archive, BatchGeneration


@admin.register(DocumentTemplate)
class DocumentTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'is_active', 'created_at', 'updated_at']
    list_filter = ['category', 'is_active']
    search_fields = ['name', 'description']


@admin.register(Signature)
class SignatureAdmin(admin.ModelAdmin):
    list_display = ['name', 'position', 'is_active', 'created_at']
    list_filter = ['is_active']


@admin.register(Archive)
class ArchiveAdmin(admin.ModelAdmin):
    list_display = ['document_number', 'title', 'recipient_name', 'template', 'document_date', 'created_at']
    list_filter = ['template__category', 'document_date']
    search_fields = ['document_number', 'title', 'recipient_name']
    date_hierarchy = 'created_at'


@admin.register(BatchGeneration)
class BatchGenerationAdmin(admin.ModelAdmin):
    list_display = ['id', 'template', 'total_documents', 'created_at']
