from django.db import models
from django.conf import settings
from datetime import datetime

# Create your models here.


class ReportConfiguration(models.Model):
    """Model to store report configurations and preferences"""
    REPORT_TYPES = [
        ('job_profitability', 'Job Profitability'),
        ('jobs_completed', 'Jobs Completed'),
        ('payment_status', 'Payment Status'),
        ('top_customers', 'Top Customers'),
        ('paper_consumption', 'Paper Consumption'),
        ('ctp_usage', 'CTP Usage'),
        ('lamination_usage', 'Lamination Usage'),
        ('envelope_jobs', 'Envelope Jobs'),
        ('sales_trends', 'Sales Trends'),
        ('collections', 'Collections'),
        ('expenses', 'Expenses'),
        ('profit_loss', 'Profit & Loss'),
        ('customer_ledger', 'Customer Ledger'),
        ('credit_vs_cash', 'Credit vs Cash'),
        ('customer_value', 'Customer Value Segmentation'),
        ('staff_salary', 'Staff Salary Summary'),
        ('overtime_analysis', 'Overtime Analysis'),
        ('staff_payouts', 'Staff Payouts'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='report_configurations'
    )
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'report_type', 'name']
        ordering = ['-is_default', '-updated_at']
        
    def __str__(self):
        return f"{self.user.username} - {self.get_report_type_display()} - {self.name}"


class SavedReport(models.Model):
    """Model to store saved reports"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_reports'
    )
    report_type = models.CharField(max_length=50, choices=ReportConfiguration.REPORT_TYPES)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    filters = models.JSONField(default=dict, blank=True)
    data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.user.username} - {self.get_report_type_display()} - {self.name}"
