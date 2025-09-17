from django.urls import path
from . import views

app_name = "jobs"

urlpatterns = [
    path("job-entry/", views.job_entry, name="job_entry"),
    path("job-lists/", views.job_lists, name="job_lists"),
    path("edit-job/<int:job_id>/", views.edit_job, name="edit_job"),
    path("delete-job/<int:job_id>/", views.delete_job, name="delete_job"),
    path("bulk-delete-jobs/", views.bulk_delete_jobs, name="bulk_delete_jobs"),
    path("bulk-mark-completed/", views.bulk_mark_completed, name="bulk_mark_completed"),
    path("customer-bulk-mark-completed/", views.customer_bulk_mark_completed, name="customer_bulk_mark_completed"),
    path("toggle-payment-status/<int:job_id>/", views.toggle_payment_status, name="toggle_payment_status"),
    path("recycle-bin/", views.recycle_bin, name="recycle_bin"),
    path("restore-job/<int:deleted_job_id>/", views.restore_job, name="restore_job"),
    path("permanent-delete-job/<int:deleted_job_id>/", views.permanent_delete_job, name="permanent_delete_job"),
    path("bulk-restore-jobs/", views.bulk_restore_jobs, name="bulk_restore_jobs"),
    path("bulk-permanent-delete-jobs/", views.bulk_permanent_delete_jobs, name="bulk_permanent_delete_jobs"),
    
    # API endpoints
    path("api/generate-job-number/", views.generate_job_number, name="generate_job_number"),
    path("api/job-details/<int:job_id>/", views.get_job_details, name="get_job_details"),
    path("api/last-job-date/", views.get_last_job_date, name="get_last_job_date"),
    
    # Export endpoints
    path("export-pdf/", views.export_pdf, name="export_pdf"),
    path("export-excel/", views.export_excel, name="export_excel"),
    

    # Staff
    path("staff/job-entry/", views.job_entry_staff, name="job_entry_staff"),
    path("staff/job-lists/", views.job_lists_staff, name="job_lists_staff"),

    # Customer
    path("customer/job-lists/", views.job_lists_customer, name="job_lists_customer"),
    
    # Test
    path("test-sorting/", views.test_sorting, name="test_sorting"),
    path("test-sorting-params/", views.test_sorting_params, name="test_sorting_params"),
    path("test-sorting-fixed/", views.test_sorting_fixed, name="test_sorting_fixed"),
]