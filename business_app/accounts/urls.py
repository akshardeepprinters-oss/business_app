from django.urls import path
from django.http import JsonResponse
from . import views, api_views
from .models import CustomerProfile

app_name = "accounts"

urlpatterns = [
    # Authentication URLs
    path("login/", views.custom_login, name="login"),
    path("logout/", views.custom_logout, name="logout"),
    
    # Dashboard URLs
    path("dashboard/", views.dashboard_home, name="dashboard"),
    path("dashboard-home/", views.dashboard_home, name="dashboard_home"),
    path("staff-dashboard/", views.staff_dashboard, name="staff_dashboard"),
    path("customer-dashboard/", views.customer_dashboard, name="customer_dashboard"),
    
    # User Management URLs (Admin only)
    path("add-user/", views.add_user, name="add_user"),
    path("all-users/", views.all_users, name="all_users"),
    path("edit-user/<int:user_id>/", views.edit_user, name="edit_user"),
    path("delete-user/<int:user_id>/", views.delete_user, name="delete_user"),
    path("bulk-delete-users/", views.bulk_delete_users, name="bulk_delete_users"),
    path("restore-user/<int:deleted_user_id>/", views.restore_user, name="restore_user"),
    path("bulk-restore-users/", views.bulk_restore_users, name="bulk_restore_users"),
    path("permanent-delete-user/<int:deleted_user_id>/", views.permanent_delete_user, name="permanent_delete_user"),
    path("bulk-permanent-delete-users/", views.bulk_permanent_delete_users, name="bulk_permanent_delete_users"),
    path("send-whatsapp-welcome/<int:user_id>/", views.send_whatsapp_welcome, name="send_whatsapp_welcome"),
    path("bulk-generate-passwords/", views.bulk_generate_passwords, name="bulk_generate_passwords"),
    path("recycle-bin/", views.recycle_bin, name="recycle_bin"),
    
    # Export URLs
    path("download-excel/", views.download_excel, name="download_excel"),
    path("download-pdf/", views.download_pdf, name="download_pdf"),
    
    # API endpoints for dashboard
    path("api/dashboard-data/", views.dashboard_data_api, name="dashboard_data_api"),
    path("api/dashboard-charts/", views.dashboard_charts_api, name="dashboard_charts_api"),
    
    # Statistics page
    path("statistics/", views.statistics_view, name="statistics"),

    # AJAX API endpoints
    path("api/user/<int:user_id>/", views.get_user_details, name="get_user_details"),
    path("api/search-customer/", api_views.search_customer, name="search_customer"),
    path("api/search-customers/", api_views.search_customers, name="search_customers"),
    path("api/get-customer-by-id/", api_views.get_customer_by_id, name="get_customer_by_id"),
]