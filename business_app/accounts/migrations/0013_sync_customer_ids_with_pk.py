from django.db import migrations

def sync_customer_ids_with_pk(apps, schema_editor):
    """Synchronize customer IDs with their primary keys"""
    CustomerProfile = apps.get_model('accounts', 'CustomerProfile')
    
    # Get all customer profiles
    customer_profiles = CustomerProfile.objects.all()
    
    # Update each profile to have a customer ID matching its primary key
    for profile in customer_profiles:
        new_id = f"CUST{profile.id:04d}"
        if profile.customer_id != new_id:
            profile.customer_id = new_id
            profile.save(update_fields=['customer_id'])

def reverse_migration(apps, schema_editor):
    """No reverse operation as it would be arbitrary"""
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0012_deleteduser_customer_id_deleteduser_customer_type_and_more'),
    ]

    operations = [
        migrations.RunPython(sync_customer_ids_with_pk, reverse_migration),
    ]