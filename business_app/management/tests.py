from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from .models import Supplier
from jobs.models import Job
from accounts.models import CustomerProfile
from payments.models import Payment
import datetime

User = get_user_model()

class SupplierManagementTest(TestCase):
    def setUp(self):
        # Create a test admin user
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass'
        )
        
        # Create a test supplier
        self.supplier = Supplier.objects.create(
            name='Test Supplier',
            phone='1234567890',
            supplier_type='ctp'
        )
        
        # Create a test client and login
        self.client = Client()
        self.client.login(username='admin', password='adminpass')
    
    def test_supplier_list_view(self):
        """Test that the supplier list view works correctly"""
        response = self.client.get(reverse('management:suppliers'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Supplier')
    
    def test_add_supplier(self):
        """Test adding a new supplier"""
        response = self.client.post(reverse('management:suppliers'), {
            'name': 'New Supplier',
            'phone': '0987654321',
            'supplier_type': 'paper'
        })
        
        # Check that we were redirected
        self.assertEqual(response.status_code, 302)
        
        # Check that the supplier was added
        self.assertTrue(Supplier.objects.filter(name='New Supplier').exists())
    
    def test_edit_supplier(self):
        """Test editing a supplier"""
        response = self.client.post(
            reverse('management:edit_supplier', args=[self.supplier.id]),
            {
                'name': 'Updated Supplier',
                'phone': '1111111111',
                'supplier_type': 'paper'
            }
        )
        
        # Check that we were redirected
        self.assertEqual(response.status_code, 302)
        
        # Check that the supplier was updated
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.name, 'Updated Supplier')
        self.assertEqual(self.supplier.phone, '1111111111')
        self.assertEqual(self.supplier.supplier_type, 'paper')
    
    def test_delete_supplier(self):
        """Test deleting a supplier"""
        response = self.client.get(
            reverse('management:delete_supplier', args=[self.supplier.id])
        )
        
        # Check that we were redirected
        self.assertEqual(response.status_code, 302)
        
        # Check that the supplier was deleted
        self.assertFalse(Supplier.objects.filter(id=self.supplier.id).exists())
    
    def test_bulk_delete_suppliers(self):
        """Test bulk deleting suppliers"""
        # Create additional suppliers
        supplier2 = Supplier.objects.create(
            name='Supplier 2',
            phone='2222222222',
            supplier_type='paper'
        )
        
        supplier3 = Supplier.objects.create(
            name='Supplier 3',
            phone='3333333333',
            supplier_type='lamination'
        )
        
        # Test bulk delete
        response = self.client.post(
            reverse('management:bulk_delete_suppliers'),
            {
                'supplier_ids': [supplier2.id, supplier3.id]
            }
        )
        
        # Check that we were redirected
        self.assertEqual(response.status_code, 302)
        
        # Check that the suppliers were deleted
        self.assertFalse(Supplier.objects.filter(id=supplier2.id).exists())
        self.assertFalse(Supplier.objects.filter(id=supplier3.id).exists())
        # The original supplier should still exist
        self.assertTrue(Supplier.objects.filter(id=self.supplier.id).exists())
