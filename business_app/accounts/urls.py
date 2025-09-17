# accounts/urls.py

from django.urls import path
from . import views
from . import api_views

app_name = "accounts"

urlpatterns = [
    path("dashboard/", views.dashboard_home, name="dashboard"),
    path("dashboard-home/", views.dashboard_home, name="dashboard_home"),
    path("customer-dashboard/", views.customer_dashboard, name="customer_dashboard"),
    path("staff-dashboard/", views.staff_dashboard, name="staff_dashboard"),
    path("job-entries/", views.job_entries, name="job_entries"),
    path("all-users/", views.all_users, name="all_users"),

    # User management
    path("add-user/", views.add_user, name="add_user"),
    path("edit-user/<int:user_id>/", views.edit_user, name="edit_user"),
    path("delete/<int:user_id>/", views.delete_user, name="delete_user"),
    path("bulk-delete/", views.bulk_delete_users, name="bulk_delete_users"),
    path("bulk-restore/", views.bulk_restore_users, name="bulk_restore_users"),
    path("restore/<int:deleted_id>/", views.restore_user, name="restore_user"),
    path("payments/", views.payment_management, name="payment_management"),

    # Recycle bin
    path("recycle-bin/", views.recycle_bin, name="recycle_bin"),
    path('user/<int:deleted_user_id>/permanent-delete/', views.permanent_delete_user, name='permanent_delete_user'),
    path("bulk-permanent-delete/", views.bulk_permanent_delete_users, name="bulk_permanent_delete_users"),
    
    # Admin tools
    path("fix-duplicate-usernames/", views.fix_duplicate_usernames, name="fix_duplicate_usernames"),
    path("bulk-generate-passwords/", views.bulk_generate_passwords, name="bulk_generate_passwords"),
    
    # Import/export
    path("download-excel/", views.download_excel, name="download_excel"),
    path("download-pdf/", views.download_pdf, name="download_pdf"),
    
    # API endpoints
    path("api/search-customer/", api_views.search_customer, name="search_customer"),
    path("api/test-auth/", views.api_test_auth, name="api_test_auth"),
    path("api/db-check/", views.api_db_check, name="api_db_check"),
    path("debug-recycle-bin/", views.debug_recycle_bin, name="debug_recycle_bin"),
    path("api/fetch-user-details/", views.fetch_user_details, name="fetch_user_details"),
    path("api/user/<int:user_id>/", views.get_user_details, name="get_user_details"),
    path("api/deleted-users/", views.api_deleted_users, name="api_deleted_users"),
    path("api/restore-user/<int:user_id>/", views.api_restore_user, name="api_restore_user"),
    path("api/permanent-delete-user/<int:user_id>/", views.api_permanent_delete_user, name="api_permanent_delete_user"),
    path("api/bulk-restore-users/", views.api_bulk_restore_users, name="api_bulk_restore_users"),
    path("api/bulk-permanent-delete-users/", views.api_bulk_permanent_delete_users, name="api_bulk_permanent_delete_users"),

    # Authentication
    path("login/", views.custom_login, name="login"),
    path("logout/", views.custom_logout, name="logout"),

    path('send-whatsapp/<int:user_id>/', views.send_whatsapp_welcome, name='send_whatsapp_welcome'),
]