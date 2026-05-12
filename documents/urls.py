from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Templates
    path('templates/', views.template_list, name='template_list'),
    path('templates/upload/', views.template_upload, name='template_upload'),
    path('templates/<int:pk>/delete/', views.template_delete, name='template_delete'),

    # Signatures
    path('signatures/', views.signature_list, name='signature_list'),
    path('signatures/upload/', views.signature_upload, name='signature_upload'),
    path('signatures/<int:pk>/delete/', views.signature_delete, name='signature_delete'),

    # Generate
    path('generate/<int:pk>/', views.generate_single, name='generate_single'),
    path('generate/<int:pk>/batch/', views.generate_batch, name='generate_batch'),
    path('generate/<int:pk>/kolektif/', views.generate_kolektif, name='generate_kolektif'),

    # Archive
    path('archives/', views.archive_list, name='archive_list'),
    path('archives/<int:pk>/', views.archive_detail, name='archive_detail'),
    path('archives/<int:pk>/download/', views.archive_download, name='archive_download'),
    path('archives/<int:pk>/download/pdf/', views.archive_download_pdf, name='archive_download_pdf'),
    path('archives/<int:pk>/regenerate/', views.archive_regenerate, name='archive_regenerate'),
    path('archives/<int:pk>/delete/', views.archive_delete, name='archive_delete'),
    path('archives/download-zip/', views.archive_download_zip, name='archive_download_zip'),
    path('archives/export/', views.archive_export_excel, name='archive_export_excel'),
]
