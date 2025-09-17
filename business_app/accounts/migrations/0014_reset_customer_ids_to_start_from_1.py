from django.db import migrations

def reset_customer_ids_to_start_from_1(apps, schema_editor):
    """Reset customer IDs to start from 1"""
    CustomerProfile = apps.get_model('accounts', 'CustomerProfile')
    
    # Get all customer profiles ordered by id
    customer_profiles = CustomerProfile.objects.all().order_by('id')
    
    # Update each customer profile with a sequential customer ID starting from 1
    for index, profile in enumerate(customer_profiles, start=1):
        profile.customer_id = f"CUST{index:03d}"
        profile.save(update_fields=['customer_id'])

def reverse_customer_ids(apps, schema_editor):
    """Revert to using primary key for customer IDs"""
    CustomerProfile = apps.get_model('accounts', 'CustomerProfile')
    
    # Get all customer profiles
    customer_profiles = CustomerProfile.objects.all()
    
    # Update each profile to have a customer ID matching its primary key
    for profile in customer_profiles:
        profile.customer_id = f"CUST{profile.id:03d}"
        profile.save(update_fields=['customer_id'])

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0013_sync_customer_ids_with_pk'),
    ]

    operations = [
        migrations.RunPython(reset_customer_ids_to_start_from_1, reverse_customer_ids),
    ]