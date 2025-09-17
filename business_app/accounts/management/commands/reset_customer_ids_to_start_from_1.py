from django.core.management.base import BaseCommand
from accounts.models import CustomerProfile
from django.db import transaction

class Command(BaseCommand):
    help = 'Reset customer ID sequence to start from 1'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without actually updating',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        self.stdout.write("🔄 Resetting Customer IDs to start from 1")
        self.stdout.write("=" * 50)
        
        # Get all customer profiles ordered by id
        customer_profiles = CustomerProfile.objects.all().order_by('id')
        profile_count = customer_profiles.count()
        
        self.stdout.write(f"Found {profile_count} customer profiles")
        
        if profile_count == 0:
            self.stdout.write(self.style.SUCCESS("✅ No customer profiles found. Nothing to reset."))
            return
            
        # Show what will be changed
        self.stdout.write("\n📋 Changes that will be made:")
        changes = []
        for index, profile in enumerate(customer_profiles, start=1):
            old_id = profile.customer_id
            new_id = f"CUST{index:03d}"
            if old_id != new_id:
                changes.append({
                    'id': profile.id,
                    'username': profile.user.username,
                    'old_id': old_id,
                    'new_id': new_id
                })
                self.stdout.write(f"  {old_id} → {new_id} ({profile.user.username})")
        
        if not changes:
            self.stdout.write(self.style.SUCCESS("✅ All customer IDs are already in sequential order."))
            return
            
        self.stdout.write(f"\n📊 Total changes needed: {len(changes)}")
        
        if dry_run:
            self.stdout.write(self.style.WARNING("⚠️  This was a dry run. No changes were made."))
            return
            
        # Confirm with user
        confirm = input("\n⚠️  Are you sure you want to proceed? Type 'yes' to confirm: ")
        if confirm.lower() != 'yes':
            self.stdout.write(self.style.WARNING("❌ Operation cancelled."))
            return
            
        # Perform updates
        updated_count = 0
        errors = []
        
        try:
            with transaction.atomic():
                for change in changes:
                    try:
                        profile = CustomerProfile.objects.get(id=change['id'])
                        profile.customer_id = change['new_id']
                        # Use update_fields to avoid triggering save() logic
                        profile.save(update_fields=['customer_id'])
                        updated_count += 1
                    except Exception as e:
                        errors.append(f"Error updating {change['old_id']}: {str(e)}")
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Transaction failed: {str(e)}"))
            return
        
        # Report results
        self.stdout.write(f"\n📊 RESULTS:")
        self.stdout.write(f"✅ Customer IDs updated: {updated_count}")
        self.stdout.write(f"❌ Errors: {len(errors)}")
        
        if errors:
            self.stdout.write(f"\n❌ ERRORS:")
            for error in errors:
                self.stdout.write(f"  {error}")
        
        self.stdout.write(
            self.style.SUCCESS(f"\n🎉 Successfully reset customer IDs to start from 1!")
        )
        self.stdout.write(f"Next new customer will get ID CUST{profile_count + 1:03d}")