from django.db import models

# Create your models here.
class Supplier(models.Model):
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
        return f"{self.name} ({self.get_supplier_type_display()})"

# Addition Models
class JobSize(models.Model):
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

class Papers(models.Model):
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

class Lamination(models.Model):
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
        if self.name:
            return f"{self.name} ({self.height} × {self.width}, {self.get_lamination_type_display()})"
        return f"{self.height} × {self.width}, {self.get_lamination_type_display()}"

class Envelope(models.Model):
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


class Stock(models.Model):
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
            return f"{self.name} - {self.height}×{self.width} ({self.get_paper_type_display()})"
        return f"{self.name} ({self.quantity} {self.unit})"
    
    @property
    def is_low_stock(self):
        """Check if stock is below reorder level"""
        return self.quantity <= self.reorder_level


class StockUsage(models.Model):
    """Track stock usage for jobs"""
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='stock_usages')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='usages')
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2, help_text="Quantity used from stock")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Stock Usage"
        verbose_name_plural = "Stock Usages"
    
    def __str__(self):
        return f"{self.stock.name} - {self.quantity_used} {self.stock.unit} (Job: {self.job.job_no})"


class UsageTemplate(models.Model):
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
        return f"{self.name} - {self.stock.name}"
    
    def calculate_usage(self, job_quantity, job_size=None, is_color=False):
        """Calculate usage based on job parameters"""
        try:
            quantity = int(job_quantity)
        except (ValueError, TypeError):
            quantity = 0
        
        usage = self.base_quantity + (self.per_sheet_quantity * quantity)
        
        if is_color:
            usage *= self.per_color_multiplier
        
        return usage
