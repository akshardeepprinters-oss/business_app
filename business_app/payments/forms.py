from django import forms
from django.contrib.auth import get_user_model
from .models import Payment
from jobs.models import Job
from accounts.models import CustomerProfile

User = get_user_model()


class PaymentForm(forms.ModelForm):
    user_id = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True, groups__name="Customer").order_by('username'),
        empty_label="Select a user...",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'Select a user'
        }),
        label='User'
    )
    
    class Meta:
        model = Payment
        # `user_id` is defined explicitly as a form field above (a ModelChoiceField
        # on User that returns the customer_id via clean_user_id). The model's
        # FK is named `user`, so we keep it out of Meta.fields and let views
        # pass user_id=cleaned_data['user_id'] to Payment.objects.create().
        fields = ['amount', 'payment_mode']
        widgets = {
            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0.00',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'payment_mode': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            )
        }
        labels = {
            'amount': 'Amount (₹)',
            'payment_mode': 'Payment Mode'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize the label for each user to show the customer ID and press name
        self.fields['user_id'].choices = [("", "Select a user...")] + [
            (user.id, f"{user.username} - {getattr(user.customer_profile, 'press_name', '') if hasattr(user, 'customer_profile') else ''}")
            for user in self.fields['user_id'].queryset
        ]
    
    def get_press_name(self, user):
        """Get press name for a user"""
        try:
            customer_profile = user.customer_profile
            return customer_profile.press_name or ""
        except CustomerProfile.DoesNotExist:
            return ""
    
    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount and amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")
        return amount
    
    def clean_user_id(self):
        user = self.cleaned_data.get('user_id')
        if not user:
            raise forms.ValidationError("Please select a user.")
        # Return the user's username (customer ID) instead of the User object
        return user.username
    
    def clean(self):
        cleaned_data = super().clean()
        user_id = cleaned_data.get('user_id')
        amount = cleaned_data.get('amount')
        
        # If we have both user and amount, validate against job balances
        if user_id and amount:
            # Get the customer profile to get the press name
            try:
                user = User.objects.get(username=user_id)
                customer_profile = user.customer_profile
                press_name = customer_profile.press_name or ""
                
                # Get total pending balance for this user (by press name)
                jobs = Job.objects.filter(
                    party_name=press_name,
                    bal_amt__gt=0
                ).exclude(
                    payment_type__in=['RECEIVED', 'RECIEVED']
                )
                
                total_pending_balance = sum(job.bal_amt for job in jobs)
                
                # Add a warning if amount exceeds total pending balance
                # (This is allowed for advance payments, but we should warn)
                if total_pending_balance > 0 and amount > total_pending_balance:
                    # We don't raise an error here as advance payments are allowed
                    # But we can add a warning in the view if needed
                    pass
            except (User.DoesNotExist, CustomerProfile.DoesNotExist):
                pass
                
        return cleaned_data