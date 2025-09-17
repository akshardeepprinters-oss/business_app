from django import forms
from .models import Supplier, JobSize, Papers, Lamination, Envelope, Stock, UsageTemplate


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'phone', 'supplier_type']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'phone': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'supplier_type': forms.Select(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
        }


class StockForm(forms.ModelForm):
    class Meta:
        model = Stock
        fields = ['name', 'material_type', 'quantity', 'unit', 'supplier', 'reorder_level', 'cost_per_unit']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'material_type': forms.HiddenInput(),
            'quantity': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'unit': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'supplier': forms.Select(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'reorder_level': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'cost_per_unit': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
        }


class PaperStockForm(forms.ModelForm):
    # Radio buttons for quantity unit (rim or sheets)
    quantity_unit = forms.ChoiceField(
        choices=Stock.QUANTITY_UNIT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'h-5 w-5 text-[#9966CC] rounded border-gray-300 focus:ring-[#9966CC]'}),
        initial='sheets'
    )
    
    class Meta:
        model = Stock
        fields = ['name', 'height', 'width', 'paper_type', 'quantity', 'quantity_unit', 
                 'supplier', 'reorder_level', 'cost_per_unit']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'height': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'width': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'paper_type': forms.Select(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'quantity': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'supplier': forms.Select(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]'}),
            'reorder_level': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
            'cost_per_unit': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#9966CC]', 'step': '0.01'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Always set material_type to 'paper'
        self.initial['material_type'] = 'paper'
    
    def save(self, commit=True):
        instance = super().save(False)
        instance.material_type = 'paper'
        instance.unit = self.cleaned_data['quantity_unit']
        if commit:
            instance.save()
        return instance

class JobSizeForm(forms.ModelForm):
    class Meta:
        model = JobSize
        fields = ['height', 'width', 'unit', 'name']
        widgets = {
            'height': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter height',
                'step': '0.01'
            }),
            'width': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter width',
                'step': '0.01'
            }),
            'unit': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]'
            }),
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional name (e.g., Business Card, A4, etc.)'
            }),
        }
        labels = {
            'height': 'Height',
            'width': 'Width',
            'unit': 'Unit',
            'name': 'Name (Optional)',
        }

class PapersForm(forms.ModelForm):
    class Meta:
        model = Papers
        fields = ['height', 'width', 'gsm', 'name']
        widgets = {
            'height': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter height',
                'step': '0.01'
            }),
            'width': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter width',
                'step': '0.01'
            }),
            'gsm': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter GSM (e.g., 80, 120, 300)'
            }),
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional name (e.g., Art Paper, Bond Paper, etc.)'
            }),
        }
        labels = {
            'height': 'Height',
            'width': 'Width',
            'gsm': 'GSM',
            'name': 'Name (Optional)',
        }

class LaminationForm(forms.ModelForm):
    class Meta:
        model = Lamination
        fields = ['height', 'width', 'lamination_type', 'name']
        widgets = {
            'height': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter height',
                'step': '0.01'
            }),
            'width': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter width',
                'step': '0.01'
            }),
            'lamination_type': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]'
            }),
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional name'
            }),
        }
        labels = {
            'height': 'Height',
            'width': 'Width',
            'lamination_type': 'Type',
            'name': 'Name (Optional)',
        }

class EnvelopeForm(forms.ModelForm):
    class Meta:
        model = Envelope
        fields = ['height', 'width', 'name']
        widgets = {
            'height': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter height',
                'step': '0.01'
            }),
            'width': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Enter width',
                'step': '0.01'
            }),
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional name'
            }),
        }
        labels = {
            'height': 'Height',
            'width': 'Width',
            'name': 'Name (Optional)',
        }


class UsageTemplateForm(forms.ModelForm):
    class Meta:
        model = UsageTemplate
        fields = ['name', 'material_type', 'stock', 'base_quantity', 'per_sheet_quantity', 
                 'per_color_multiplier', 'min_job_size', 'max_job_size', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Template name'
            }),
            'material_type': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]'
            }),
            'stock': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]'
            }),
            'base_quantity': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'per_sheet_quantity': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'step': '0.0001',
                'placeholder': '0.0000'
            }),
            'per_color_multiplier': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'step': '0.01',
                'placeholder': '1.00'
            }),
            'min_job_size': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional minimum job size'
            }),
            'max_job_size': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#9966CC]',
                'placeholder': 'Optional maximum job size'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'h-5 w-5 text-[#9966CC] rounded border-gray-300 focus:ring-[#9966CC]'
            }),
        }
        labels = {
            'name': 'Template Name',
            'material_type': 'Material Type',
            'stock': 'Stock Item',
            'base_quantity': 'Base Quantity per Job',
            'per_sheet_quantity': 'Additional Quantity per Sheet',
            'per_color_multiplier': 'Color Job Multiplier',
            'min_job_size': 'Minimum Job Size (Optional)',
            'max_job_size': 'Maximum Job Size (Optional)',
            'is_active': 'Active',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter stock items based on material type
        if 'material_type' in self.data:
            material_type = self.data['material_type']
            self.fields['stock'].queryset = Stock.objects.filter(material_type=material_type)
        elif self.instance.pk:
            self.fields['stock'].queryset = Stock.objects.filter(material_type=self.instance.material_type)