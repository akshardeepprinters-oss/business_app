from django import forms
from .models import Job

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'date',
            'party_name',
            'job_size',
            'paper',
            'quantity',
            'total',
            'payment_type',
            'job_details',
            'ctp',
            'paper_by',
            'narration',
            'lami_size',
            'enve_size',
            'ctp_no',
            'cost',
            'paper_cost',
            'lami_cost',
            'enve_cost',
            'received',
            'bal_amt',
            'approval_status',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'party_name': forms.TextInput(attrs={'class': 'form-control'}),
            'job_size': forms.TextInput(attrs={'class': 'form-control'}),
            'paper': forms.TextInput(attrs={'class': 'form-control'}),
            'quantity': forms.TextInput(attrs={'class': 'form-control'}),
            'total': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'payment_type': forms.Select(attrs={'class': 'form-control'}),
            'job_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'ctp': forms.TextInput(attrs={'class': 'form-control'}),
            'paper_by': forms.TextInput(attrs={'class': 'form-control'}),
            'narration': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'lami_size': forms.TextInput(attrs={'class': 'form-control'}),
            'enve_size': forms.TextInput(attrs={'class': 'form-control'}),
            'ctp_no': forms.NumberInput(attrs={'class': 'form-control'}),
            'cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'paper_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'lami_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'enve_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'received': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'bal_amt': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'approval_status': forms.Select(attrs={'class': 'form-control'}),
        }