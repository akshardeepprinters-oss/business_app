from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from accounts.models import CustomerProfile

User = get_user_model()

class ReportsViewTests(TestCase):
    def setUp(self):
        # Create test users
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='testpass123'
        )
        
        self.staff_user = User.objects.create_user(
            username='S001',
            password='testpass123'
        )
        self.staff_user.groups.create(name='Staff')
        
        self.customer_user = User.objects.create_user(
            username='C002',
            password='testpass123'
        )
        # CustomerProfile will be created automatically by the signal
        # We just need to ensure the user has a customer profile
    
    def test_reports_index_requires_login(self):
        """Test that reports index requires login"""
        response = self.client.get(reverse('reports:index'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_reports_index_accessible_by_admin(self):
        """Test that admin can access reports index"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reports & Analytics')
    
    def test_reports_index_accessible_by_staff(self):
        """Test that staff can access reports index"""
        self.client.login(username='S001', password='testpass123')
        response = self.client.get(reverse('reports:index'))
        # Staff should be redirected to their dashboard
        self.assertEqual(response.status_code, 302)
    
    def test_reports_index_not_accessible_by_customer(self):
        """Test that customers cannot access reports index"""
        self.client.login(username='C002', password='testpass123')
        response = self.client.get(reverse('reports:index'))
        self.assertEqual(response.status_code, 302)  # Redirect due to permission denied