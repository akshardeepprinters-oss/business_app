from django.contrib import admin
from .models import Supplier, JobSize, Papers, Lamination, Envelope, Stock, StockUsage, UsageTemplate

# Register your models here.
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_supplier_type_display', 'phone', 'created_at')
    list_filter = ('supplier_type',)
    search_fields = ('name', 'phone')
    ordering = ('name',)

@admin.register(JobSize)
class JobSizeAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'height', 'width', 'unit', 'name', 'created_at')
    list_filter = ('unit', 'created_at')
    search_fields = ('name', 'height', 'width')
    ordering = ('-created_at',)

@admin.register(Papers)
class PapersAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'height', 'width', 'gsm', 'unit', 'name', 'created_at')
    list_filter = ('unit', 'gsm', 'created_at')
    search_fields = ('name', 'height', 'width', 'gsm')
    ordering = ('-created_at',)

@admin.register(Lamination)
class LaminationAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'height', 'width', 'lamination_type', 'name', 'created_at')
    list_filter = ('lamination_type', 'created_at')
    search_fields = ('name', 'height', 'width', 'lamination_type')
    ordering = ('-created_at',)

@admin.register(Envelope)
class EnvelopeAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'height', 'width', 'name', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name', 'height', 'width')
    ordering = ('-created_at',)

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('name', 'material_type', 'quantity', 'unit', 'is_low_stock', 'supplier', 'created_at')
    list_filter = ('material_type', 'supplier', 'created_at')
    search_fields = ('name', 'material_type')
    ordering = ('-created_at',)

@admin.register(StockUsage)
class StockUsageAdmin(admin.ModelAdmin):
    list_display = ('stock', 'job', 'quantity_used', 'created_at')
    list_filter = ('stock__material_type', 'created_at')
    search_fields = ('stock__name', 'job__job_no', 'job__party_name')
    ordering = ('-created_at',)

@admin.register(UsageTemplate)
class UsageTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'material_type', 'stock', 'base_quantity', 'per_sheet_quantity', 'is_active', 'created_at')
    list_filter = ('material_type', 'is_active', 'created_at')
    search_fields = ('name', 'stock__name')
    ordering = ('-created_at',)