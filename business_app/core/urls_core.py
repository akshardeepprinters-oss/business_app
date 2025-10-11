from django.urls import path
from core import views

app_name = 'core'

urlpatterns = [
    path('backup/', views.backup_management, name='backup_management'),
    path('backup/download/<str:backup_filename>/', views.download_backup_view, name='download_backup'),
]