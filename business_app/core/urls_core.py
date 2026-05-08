from django.urls import path
from core import views

app_name = 'core'

urlpatterns = [
    path('backup/', views.backup_management, name='backup_management'),
    path('backup/create/', views.create_backup_view, name='create_backup'),
    path('backup/upload/', views.upload_backup_view, name='upload_backup'),
    path('backup/restore/', views.restore_backup_view, name='restore_backup'),
    path('backup/delete/', views.delete_backup_view, name='delete_backup'),
    path('backup/download/<str:backup_filename>/', views.download_backup_view, name='download_backup'),
    
    # Update Box (Dashboard Chat) API
    path('api/updates/', views.get_updates, name='get_updates'),
    path('api/updates/send/', views.send_update, name='send_update'),
    path('api/updates/<int:pk>/edit/', views.edit_update, name='edit_update'),
    path('api/updates/<int:pk>/delete/', views.delete_update, name='delete_update'),
]