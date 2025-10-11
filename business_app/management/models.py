from django.db import models
from core.backup_mixin import BackupMixin

# Create your models here.
class Supplier(BackupMixin, models.Model):
    SUPPLIER_TYPES = (
        ('ctp', 'CTP'),
        ('paper', 'Paper'),
        ('lamination', 'Lamination'),
        ('envelope', 'Envelope'),
        ('binding', 'Binding'),
        ('other', 'Other'),
    )
    
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    supplier_type = models.CharField(max_length=20, choices=SUPPLIER_TYPES)
    order_index = models.PositiveIntegerField(default=0, help_text="Order in dropdown")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order_index', 'name']
    
    def __str__(self):
        supplier_type_dict = dict(self.SUPPLIER_TYPES)
        supplier_type_value = self.supplier_type
        supplier_type_display = supplier_type_dict.get(supplier_type_value, supplier_type_value) if supplier_type_value else supplier_type_value
        return f"{self.name} ({supplier_type_display})"

# Addition Models
class JobSize(BackupMixin, models.Model):
    """Job Size with height and width dimensions"""
    height = models.DecimalField(max_digits=8, decimal_places=2, help_text="Height in inches or cm")
    width = models.DecimalField(max_digits=8, decimal_places=2, help_text="Width in inches or cm")
    name = models.CharField(max_length=255, blank=True, help_text="Optional name for this size")
    unit = models.CharField(max_length=10, choices=[('inches', 'Inches'), ('cm', 'Centimeters')], default='inches')
    order_index = models.PositiveIntegerField(default=0, help_text="Order in dropdown")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [['height', 'width', 'unit']]
        ordering = ['order_index', 'name']
        verbose_name = "Job Size"
        verbose_name_plural = "Job Sizes"
    
    def __str__(self):
        if self.name:
            return f"{self.name} ({self.height} × {self.width} {self.unit})"
        return f"{self.height} × {self.width} {self.unit}"

class Papers(BackupMixin, models.Model):
    """Paper specifications with height, width, and GSM"""
    height = models.DecimalField(max_digits=8, decimal_places=2, help_text="Height in inches or cm")
    width = models.DecimalField(max_digits=8, decimal_places=2, help_text="Width in inches or cm")
    gsm = models.PositiveIntegerField(help_text="GSM (Grams per Square Meter)")
    name = models.CharField(max_length=255, blank=True, help_text="Optional name for this paper type")
    unit = models.CharField(max_length=10, choices=[('inches', 'Inches'), ('cm', 'Centimeters')], default='inches')
    order_index = models.PositiveIntegerField(default=0, help_text="Order in dropdown")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [['height', 'width', 'gsm', 'unit']]
        ordering = ['order_index', 'name']
        verbose_name = "Paper"
        verbose_name_plural = "Papers"
    
    def __str__(self):
        if self.name:
            return f"{self.name} ({self.height} × {self.width} {self.unit}, {self.gsm} GSM)"
        return f"{self.height} × {self.width} {self.unit}, {self.gsm} GSM"

class Lamination(BackupMixin, models.Model):
    """Lamination specifications with height, width, and type"""
    LAMINATION_TYPES = (
        ('glossy', 'Glossy'),
        ('matte', 'Matte'),
        ('soft_touch', 'Soft Touch'),
        ('uv', 'UV Coating'),
        ('thermal', 'Thermal'),
        ('other', 'Other'),
    )
    
    height = models.DecimalField(max_digits=8, decimal_places=2, help_text="Height in inches or cm")
    width = models.DecimalField(max_digits=8, decimal_places=2, help_text="Width in inches or cm")
    lamination_type = models.CharField(max_length=20, choices=LAMINATION_TYPES, help_text="Type of lamination")
    name = models.CharField(max_length=255, blank=True, help_text="Optional name for this lamination type")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [['height', 'width', 'lamination_type']]
        verbose_name = "Lamination"
        verbose_name_plural = "Laminations"
    
    def __str__(self):
        lamination_type_dict = dict(self.LAMINATION_TYPES)
        lamination_type_value = self.lamination_type
        lamination_type_display = lamination_type_dict.get(lamination_type_value, lamination_type_value) if lamination_type_value else lamination_type_value
        if self.name:
            return f"{self.name} ({self.height} × {self.width}, {lamination_type_display})"
        return f"{self.height} × {self.width}, {lamination_type_display}"

class Envelope(BackupMixin, models.Model):
    """Envelope specifications with height and width"""
    height = models.DecimalField(max_digits=8, decimal_places=2, help_text="Height in inches or cm")
    width = models.DecimalField(max_digits=8, decimal_places=2, help_text="Width in inches or cm")
    name = models.CharField(max_length=255, blank=True, help_text="Optional name for this envelope size")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [['height', 'width']]
        verbose_name = "Envelope"
        verbose_name_plural = "Envelopes"
    
    def __str__(self):
        if self.name:
            return f"{self.name} ({self.height} × {self.width})"
        return f"{self.height} × {self.width}"


class Stock(BackupMixin, models.Model):
    """Stock management for materials"""
    MATERIAL_TYPES = (
        ('paper', 'Paper'),
        ('ink', 'Ink'),
        ('chemicals', 'Chemicals'),
    )
    
    PAPER_TYPES = (
        ('art_paper', 'Art Paper'),
        ('matte', 'Matte'),
        ('glossy', 'Glossy'),
        ('bond', 'Bond'),
    )
    
    QUANTITY_UNIT_CHOICES = (
        ('rim', 'Rim'),
        ('sheets', 'Sheets'),
    )
    
    name = models.CharField(max_length=255, help_text="Name of the material")
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPES, help_text="Type of material")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, help_text="Current quantity in stock")
    unit = models.CharField(max_length=50, help_text="Unit of measurement (e.g., sheets, kg, liters)")
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, help_text="Supplier of this material")
    reorder_level = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Minimum quantity before reorder")
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Cost per unit")
    order_index = models.PositiveIntegerField(default=0, help_text="Order in dropdown")
    
    # Paper-specific fields
    height = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="Height in inches or cm")
    width = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="Width in inches or cm")
    paper_type = models.CharField(max_length=20, choices=PAPER_TYPES, null=True, blank=True, help_text="Type of paper")
    quantity_unit = models.CharField(max_length=10, choices=QUANTITY_UNIT_CHOICES, null=True, blank=True, help_text="Whether quantity is measured in rims or sheets")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order_index', 'name']
        verbose_name = "Stock"
        verbose_name_plural = "Stock"
    
    def __str__(self):
        if self.material_type == 'paper' and self.height and self.width:
            paper_type_dict = dict(self.PAPER_TYPES)
            paper_type_value = self.paper_type
            paper_type_display = paper_type_dict.get(paper_type_value, paper_type_value) if paper_type_value else paper_type_value
            return f"{self.name} - {self.height}×{self.width} ({paper_type_display})"
        return f"{self.name} ({self.quantity} {self.unit})"
    
    @property
    def is_low_stock(self):
        """Check if stock is below reorder level"""
        return self.quantity <= self.reorder_level


class StockUsage(BackupMixin, models.Model):
    """Track stock usage for jobs"""
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='stock_usages')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='usages')
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2, help_text="Quantity used from stock")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Stock Usage"
        verbose_name_plural = "Stock Usages"
    
    def __str__(self):
        # Access the related fields properly
        stock_unit = getattr(self.stock, 'unit', 'units') if self.stock else 'units'
        job_no = getattr(self.job, 'job_no', 'Unknown Job') if self.job else 'Unknown Job'
        return f"{getattr(self.stock, 'name', 'Unknown Stock')} - {self.quantity_used} {stock_unit} (Job: {job_no})"


class UsageTemplate(BackupMixin, models.Model):
    """Templates for calculating material usage based on job parameters"""
    MATERIAL_TYPES = (
        ('ink', 'Ink'),
        ('chemicals', 'Chemicals'),
    )
    
    name = models.CharField(max_length=255, help_text="Template name")
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPES, help_text="Type of material")
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, help_text="Stock item this template applies to")
    
    # Usage calculation parameters
    base_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Base quantity per job")
    per_sheet_quantity = models.DecimalField(max_digits=10, decimal_places=4, default=0, help_text="Additional quantity per sheet")
    per_color_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1, help_text="Multiplier for color jobs")
    
    # Job size filters (optional)
    min_job_size = models.CharField(max_length=100, blank=True, help_text="Minimum job size this applies to")
    max_job_size = models.CharField(max_length=100, blank=True, help_text="Maximum job size this applies to")
    
    is_active = models.BooleanField(default=True, help_text="Whether this template is active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Usage Template"
        verbose_name_plural = "Usage Templates"
    
    def __str__(self):
        stock_name = getattr(self.stock, 'name', 'Unknown Stock') if self.stock else 'Unknown Stock'
        return f"{self.name} - {stock_name}"
    
    def calculate_usage(self, job_quantity, job_size=None, is_color=False):
        """Calculate usage based on job parameters"""
        try:
            quantity = int(job_quantity)
        except (ValueError, TypeError):
            quantity = 0
        
        usage = float(self.base_quantity) + (float(self.per_sheet_quantity) * quantity)
        
        if is_color:
            usage *= float(self.per_color_multiplier)
        
        return usage
