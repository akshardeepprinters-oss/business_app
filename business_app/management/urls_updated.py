from django.urls import path
from . import views

app_name = "management"

urlpatterns = [
    # Additions URLs
    path("additions/job-size/", views.additions_job_size, name="additions_job_size"),
    path("additions/papers/", views.additions_papers, name="additions_papers"),
    path("additions/lamination/", views.additions_lamination, name="additions_lamination"),
    path("additions/envelope/", views.additions_envelope, name="additions_envelope"),
    path("additions/binding/", views.additions_binding, name="additions_binding"),
    path("additions/others/", views.additions_others, name="additions_others"),
    
    # Suppliers URLs
    # Suppliers
    path("suppliers/", views.suppliers, name="suppliers"),
    path("suppliers/ctp/", views.suppliers_ctp, name="suppliers_ctp"),
    path("suppliers/paper/", views.suppliers_paper, name="suppliers_paper"),
    path("suppliers/lamination/", views.suppliers_lamination, name="suppliers_lamination"),
    path("suppliers/envelope/", views.suppliers_envelope, name="suppliers_envelope"),
    path("suppliers/binding/", views.suppliers_binding, name="suppliers_binding"),
    path("suppliers/others/", views.suppliers_others, name="suppliers_others"),
    path("suppliers/delete/<int:supplier_id>/", views.delete_supplier, name="delete_supplier"),
    path("suppliers/bulk-delete/", views.bulk_delete_suppliers, name="bulk_delete_suppliers"),
    path("suppliers/edit/<int:supplier_id>/", views.edit_supplier, name="edit_supplier"),
    
    # Stock URLs
    path("stock/", views.stock_management, name="stock_management"),
    path("stock/paper/", views.stock_paper, name="stock_paper"),
    path("stock/ink/", views.stock_ink, name="stock_ink"),
    path("stock/chemicals/", views.stock_chemicals, name="stock_chemicals"),
    path("stock/paper/<int:stock_id>/", views.get_paper_stock, name="get_paper_stock"),
    path("stock/delete/<int:stock_id>/", views.delete_stock, name="delete_stock"),
    path("stock/bulk-delete/", views.bulk_delete_stock, name="bulk_delete_stock"),
    
    # Reports URLs
    path("reports/<str:report_type>/", views.reports, name="reports"),
    path("reports/", views.reports, name="reports_default"),
    
    # Export URLs
    path("export-report-pdf/<str:report_type>/", views.export_report_pdf, name="export_report_pdf"),
    path("export-report-excel/<str:report_type>/", views.export_report_excel, name="export_report_excel"),
    path("export-supplier-report-pdf/<str:supplier_type>/", views.export_supplier_report_pdf, name="export_supplier_report_pdf"),
    path("export-supplier-report-excel/<str:supplier_type>/", views.export_supplier_report_excel, name="export_supplier_report_excel"),
    
    # API endpoints
    path("api/suppliers/", views.get_suppliers, name="get_suppliers"),
    path("api/supplier/<int:supplier_id>/", views.get_supplier_details, name="get_supplier_details"),
    path("api/supplier-report/<int:supplier_id>/", views.get_supplier_report_data, name="get_supplier_report_data"),
    path("api/job-sizes/", views.get_job_sizes, name="get_job_sizes"),
    path("api/papers/", views.get_papers, name="get_papers"),
    path("api/laminations/", views.get_laminations, name="get_laminations"),
    path("api/additions/", views.get_additions, name="get_additions"),
    path("api/stock/", views.get_stock, name="get_stock"),
    path("api/reorder-suppliers/", views.reorder_suppliers, name="reorder_suppliers"),
    path("api/reorder-additions/", views.reorder_additions, name="reorder_additions"),
    path("api/reorder-stock/", views.reorder_stock, name="reorder_stock"),
    path("api/job-size/<int:item_id>/", views.get_job_size_details, name="get_job_size_details"),
    path("api/papers/<int:item_id>/", views.get_paper_details, name="get_paper_details"),
    path("api/lamination/<int:item_id>/", views.get_lamination_details, name="get_lamination_details"),
    path("api/envelope/<int:item_id>/", views.get_envelope_details, name="get_envelope_details"),
    

    
    # Usage Templates URLs (redirected to stock management)
    path("usage-templates/", views.usage_templates, name="usage_templates"),
    path("usage-templates/delete/<int:template_id>/", views.delete_usage_template, name="delete_usage_template"),
    path("api/stock-by-material/", views.get_stock_by_material_type, name="get_stock_by_material_type"),
]