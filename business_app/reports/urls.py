from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    # Index URL
    path('', views.index, name='index'),
    
    # Dashboard URLs
    path('dashboard/', views.dashboard_home, name='dashboard_home'),
    
    # Job Reports URLs
    path('jobs/profitability/', views.job_profitability_report, name='job_profitability_report'),
    path('jobs/completed/', views.jobs_completed_report, name='jobs_completed_report'),
    path('jobs/payment-status/', views.jobs_payment_status_report, name='jobs_payment_status_report'),
    path('jobs/top-customers/', views.top_customers_report, name='top_customers_report'),
    
    # Material Reports URLs
    path('materials/paper-consumption/', views.paper_consumption_report, name='paper_consumption_report'),
    path('materials/ctp-usage/', views.ctp_usage_report, name='ctp_usage_report'),
    path('materials/lamination-usage/', views.lamination_usage_report, name='lamination_usage_report'),
    path('materials/envelope-jobs/', views.envelope_jobs_report, name='envelope_jobs_report'),
    
    # Financial Reports URLs
    path('financial/sales-trends/', views.sales_trends_report, name='sales_trends_report'),
    path('financial/collections/', views.collections_report, name='collections_report'),
    path('financial/expenses/', views.expenses_report, name='expenses_report'),
    path('financial/profit-loss/', views.profit_loss_report, name='profit_loss_report'),
    
    # Customer Reports URLs
    path('customers/ledger/', views.customer_ledger_report, name='customer_ledger_report'),
    path('customers/credit-vs-cash/', views.credit_vs_cash_report, name='credit_vs_cash_report'),
    path('customers/value-segmentation/', views.customer_value_segmentation_report, name='customer_value_segmentation_report'),
    
    # Staff Reports URLs
    path('staff/salary-summary/', views.staff_salary_summary_report, name='staff_salary_summary_report'),
    path('staff/overtime-analysis/', views.staff_overtime_analysis_report, name='staff_overtime_analysis_report'),
    path('staff/payouts/', views.staff_payouts_report, name='staff_payouts_report'),
    
    # API endpoints for dynamic data
    path('api/job-profitability-data/', views.job_profitability_data, name='job_profitability_data'),
    path('api/dashboard-summary/', views.dashboard_summary_data, name='dashboard_summary_data'),
    path('api/top-customers-data/', views.top_customers_data, name='top_customers_data'),
    
    # Export URLs
    path('export/job-profitability-excel/', views.export_job_profitability_excel, name='export_job_profitability_excel'),
    path('export/job-profitability-pdf/', views.export_job_profitability_pdf, name='export_job_profitability_pdf'),
    path('export/top-customers-excel/', views.export_top_customers_excel, name='export_top_customers_excel'),
    path('export/top-customers-pdf/', views.export_top_customers_pdf, name='export_top_customers_pdf'),
]