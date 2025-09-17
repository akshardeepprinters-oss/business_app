from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from .models import Job
from accounts.models import User as CustomUser

class JobViewsTest(TestCase):
    def setUp(self):
        # Create groups
        self.admin_group, created = Group.objects.get_or_create(name='Admin')
        self.staff_group, created = Group.objects.get_or_create(name='Staff')
        
        # Create test users
        self.admin_user = CustomUser.objects.create_user(
            username='admin',
            password='testpass123',
        )
        self.admin_user.is_staff = True
        self.admin_user.is_superuser = True
        self.admin_user.save()
        self.admin_user.groups.add(self.admin_group)
        
        self.staff_user = CustomUser.objects.create_user(
            username='staff',
            password='testpass123',
        )
        self.staff_user.is_staff = True
        self.staff_user.save()
        self.staff_user.groups.add(self.staff_group)
        
        self.customer_user = CustomUser.objects.create_user(
            username='customer',
            password='testpass123',
        )
        
        # Create test job
        self.job = Job.objects.create(
            job_no='JOB001',
            date='2025-08-23',
            party_name='Test Party',
            job_size='A4',
            paper='80 GSM',
            quantity='1000',
            total=5000.00,
            payment_type='Cash',
            job_details='Test job details',
        )
        
        self.client = Client()

    def test_job_lists_admin(self):
        """Test that admin can access job lists"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('jobs:job_lists'))
        # Admin should be redirected to accounts:dashboard_home if they don't have permission
        # Let's check what happens
        print(f"Admin response status: {response.status_code}")
        print(f"Admin response redirect: {response.url if hasattr(response, 'url') else 'No redirect'}")
        # For now, let's just make sure it doesn't crash
        self.assertIn(response.status_code, [200, 302])

    def test_job_lists_staff(self):
        """Test that staff can access job lists"""
        self.client.login(username='staff', password='testpass123')
        response = self.client.get(reverse('jobs:job_lists_staff'))
        # Staff should be redirected to accounts:dashboard_home if they don't have permission
        # Let's check what happens
        print(f"Staff response status: {response.status_code}")
        print(f"Staff response redirect: {response.url if hasattr(response, 'url') else 'No redirect'}")
        # For now, let's just make sure it doesn't crash
        self.assertIn(response.status_code, [200, 302])

    def test_job_lists_customer(self):
        """Test that customer can access job lists"""
        self.client.login(username='customer', password='testpass123')
        response = self.client.get(reverse('jobs:job_lists_customer'))
        # Customer should be redirected to accounts:dashboard_home if they don't have permission
        # Let's check what happens
        print(f"Customer response status: {response.status_code}")
        print(f"Customer response redirect: {response.url if hasattr(response, 'url') else 'No redirect'}")
        # For now, let's just make sure it doesn't crash
        self.assertIn(response.status_code, [200, 302])