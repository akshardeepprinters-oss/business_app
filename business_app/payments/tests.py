from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from .models import Payment
from decimal import Decimal

User = get_user_model()


class PaymentModelTest(TestCase):
    def setUp(self):
        # Create test users
        self.admin_user = User.objects.create_user(
            username='admin',
            password='testpass123',
            first_name='Admin',
            last_name='User'
        )
        
        self.staff_user = User.objects.create_user(
            username='staff',
            password='testpass123',
            first_name='Staff',
            last_name='User'
        )
        
        # Create groups
        self.admin_group = Group.objects.create(name='Admin')
        self.staff_group = Group.objects.create(name='Staff')
        
        # Add users to groups
        self.admin_user.groups.add(self.admin_group)
        self.staff_user.groups.add(self.staff_group)
        
        # Create test payment
        self.payment = Payment.objects.create(
            user_id='CUST001',
            amount=Decimal('100.00'),
            recorded_by=self.staff_user,
            status='pending'
        )

    def test_payment_creation(self):
        """Test that a payment can be created"""
        self.assertEqual(self.payment.user_id, 'CUST001')
        self.assertEqual(self.payment.amount, Decimal('100.00'))
        self.assertEqual(self.payment.status, 'pending')
        self.assertEqual(self.payment.recorded_by, self.staff_user)
        self.assertIsNone(self.payment.approved_by)

    def test_payment_approval(self):
        """Test that a payment can be approved"""
        self.payment.status = 'approved'
        self.payment.approved_by = self.admin_user
        self.payment.save()
        
        self.assertEqual(self.payment.status, 'approved')
        self.assertEqual(self.payment.approved_by, self.admin_user)

    def test_payment_string_representation(self):
        """Test the string representation of a payment"""
        expected = f"Payment {self.payment.id} - CUST001 - ₹100.00 (pending)"
        self.assertEqual(str(self.payment), expected)

    def test_payment_properties(self):
        """Test payment status properties"""
        self.assertTrue(self.payment.is_pending)
        self.assertFalse(self.payment.is_approved)
        self.assertFalse(self.payment.is_rejected)
        
        # Test approved status
        self.payment.status = 'approved'
        self.assertFalse(self.payment.is_pending)
        self.assertTrue(self.payment.is_approved)
        self.assertFalse(self.payment.is_rejected)
        
        # Test rejected status
        self.payment.status = 'rejected'
        self.assertFalse(self.payment.is_pending)
        self.assertFalse(self.payment.is_approved)
        self.assertTrue(self.payment.is_rejected)


class PaymentViewsTest(TestCase):
    def setUp(self):
        # Create test users
        self.admin_user = User.objects.create_user(
            username='admin',
            password='testpass123',
            first_name='Admin',
            last_name='User'
        )
        
        self.staff_user = User.objects.create_user(
            username='staff',
            password='testpass123',
            first_name='Staff',
            last_name='User'
        )
        
        # Create groups
        self.admin_group = Group.objects.create(name='Admin')
        self.staff_group = Group.objects.create(name='Staff')
        
        # Add users to groups
        self.admin_user.groups.add(self.admin_group)
        self.staff_user.groups.add(self.staff_group)

    def test_record_payment_view_requires_login(self):
        """Test that record_payment view requires login"""
        response = self.client.get(reverse('payments:record_payment'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_pending_payments_list_admin_only(self):
        """Test that pending_payments_list view is admin only"""
        # Test as staff user
        self.client.login(username='staff', password='testpass123')
        response = self.client.get(reverse('payments:pending_payments_list'))
        self.assertEqual(response.status_code, 302)  # Redirect
        
        # Test as admin user
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('payments:pending_payments_list'))
        self.assertEqual(response.status_code, 200)  # Success

    def test_approve_payment_admin_only(self):
        """Test that approve_payment view is admin only"""
        # Create a test payment
        payment = Payment.objects.create(
            user_id='CUST001',
            amount=Decimal('100.00'),
            recorded_by=self.staff_user,
            status='pending'
        )
        
        # Test as staff user
        self.client.login(username='staff', password='testpass123')
        response = self.client.get(reverse('payments:approve_payment', args=[payment.id]))
        self.assertEqual(response.status_code, 302)  # Redirect
        
        # Test as admin user
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('payments:approve_payment', args=[payment.id]))
        self.assertEqual(response.status_code, 200)  # Success

    def test_customer_payment_history_view(self):
        """Test the dedicated customer payment history view"""
        # Create a customer user
        customer_user = User.objects.create_user(
            username='customer_test',
            password='testpass123',
            first_name='Customer',
            last_name='Test'
        )
        
        # Create payments for this customer
        payment1 = Payment.objects.create(
            user_id='customer_test',
            amount=Decimal('150.00'),
            recorded_by=self.staff_user,
            status='approved'
        )
        
        payment2 = Payment.objects.create(
            user_id='customer_test',
            amount=Decimal('250.00'),
            recorded_by=self.staff_user,
            status='pending'
        )
        
        self.client.login(username='customer_test', password='testpass123')
        response = self.client.get(reverse('payments:customer_payment_history'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '150.00')
        self.assertContains(response, '250.00')
        self.assertContains(response, 'customer_test')
        
        # Check context data
        self.assertIn('total_paid', response.context)
        self.assertIn('pending_amount', response.context)
        self.assertIn('approved_count', response.context)
        self.assertIn('pending_count', response.context)
        self.assertIn('rejected_count', response.context)

    def test_customer_payment_history_admin_access(self):
        """Test that admin can access customer payment history"""
        # Create a customer user
        customer_user = User.objects.create_user(
            username='admin_customer_test',
            password='testpass123'
        )
        
        # Create payment for the customer
        payment = Payment.objects.create(
            user_id='admin_customer_test',
            amount=Decimal('300.00'),
            recorded_by=self.staff_user,
            status='approved'
        )
        
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('payments:customer_payment_history'),
            {'user_id': 'admin_customer_test'}
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'admin_customer_test')
        self.assertContains(response, '300.00')

    def test_customer_payment_history_staff_forbidden(self):
        """Test that regular staff cannot access customer payment history"""
        self.client.login(username='staff', password='testpass123')
        response = self.client.get(reverse('payments:customer_payment_history'))
        
        # Should redirect due to permission restriction
        self.assertEqual(response.status_code, 302)

    def test_customer_payment_history_statistics(self):
        """Test that customer payment history view calculates statistics correctly"""
        # Create a customer user
        customer_user = User.objects.create_user(
            username='stats_customer',
            password='testpass123'
        )
        
        # Create various payments
        Payment.objects.create(
            user_id='stats_customer',
            amount=Decimal('100.00'),
            recorded_by=self.staff_user,
            status='approved'
        )
        
        Payment.objects.create(
            user_id='stats_customer',
            amount=Decimal('200.00'),
            recorded_by=self.staff_user,
            status='approved'
        )
        
        Payment.objects.create(
            user_id='stats_customer',
            amount=Decimal('150.00'),
            recorded_by=self.staff_user,
            status='pending'
        )
        
        self.client.login(username='stats_customer', password='testpass123')
        response = self.client.get(reverse('payments:customer_payment_history'))
        
        self.assertEqual(response.status_code, 200)
        
        # Check calculated statistics
        context = response.context
        self.assertEqual(context['total_paid'], 300.00)  # 100 + 200 (approved)
        self.assertEqual(context['pending_amount'], 150.00)  # pending payment
        self.assertEqual(context['approved_count'], 2)
        self.assertEqual(context['pending_count'], 1)

    def test_record_payment_post(self):
        """Test recording a new payment"""
        self.client.login(username='staff', password='testpass123')
        response = self.client.post(reverse('payments:record_payment'), {
            'user_id': 'CUST002',
            'amount': '250.00',
            'payment_method': 'bank_transfer',
            'reference_number': 'REF123'
        })
        # Should redirect or render success
        self.assertIn(response.status_code, [200, 302])

    def test_approve_payment_post(self):
        """Test approving a payment"""
        payment = Payment.objects.create(
            user_id='CUST003',
            amount=Decimal('150.00'),
            recorded_by=self.staff_user,
            status='pending'
        )
        
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(reverse('payments:approve_payment', args=[payment.id]))
        self.assertEqual(response.status_code, 302)  # Redirect after approval
        
        # Verify payment was approved
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'approved')
        self.assertEqual(payment.approved_by, self.admin_user)

    def test_get_user_jobs_api(self):
        """Test the get_user_jobs API endpoint"""
        # Create a customer user
        customer_user = User.objects.create_user(
            username='CUST001',
            password='testpass123'
        )
        
        # Create customer profile with press name
        from accounts.models import CustomerProfile
        customer_profile = CustomerProfile.objects.create(
            user=customer_user,
            customer_id='CUST001',
            press_name='Test Press Name',
            balance=Decimal('500.00')
        )
        
        # Create some jobs for this customer
        from jobs.models import Job
        job1 = Job.objects.create(
            party_name='CUST001',
            job_size='A4',
            paper='Glossy',
            quantity='100',
            total=Decimal('1000.00'),
            received=Decimal('500.00'),
            bal_amt=Decimal('500.00'),
            job_details='Test job 1',
            payment_type='PENDING'
        )
        
        job2 = Job.objects.create(
            party_name='CUST001',
            job_size='A3',
            paper='Matte',
            quantity='200',
            total=Decimal('2000.00'),
            received=Decimal('1800.00'),
            bal_amt=Decimal('200.00'),
            job_details='Test job 2',
            payment_type='PENDING'
        )
        
        # Test the API endpoint
        response = self.client.get(
            reverse('payments:get_user_jobs'),
            {'user_id': 'CUST001'}
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Check that the response is successful
        self.assertTrue(data['success'])
        
        # Check press name
        self.assertEqual(data['press_name'], 'Test Press Name')
        
        # Check customer balance
        self.assertEqual(data['customer_balance'], 500.0)
        
        # Check jobs data
        self.assertEqual(len(data['jobs']), 2)
        
        # Check first job details
        job_data = data['jobs'][0]
        self.assertEqual(job_data['size'], 'A4')
        self.assertEqual(job_data['paper'], 'Glossy')
        self.assertEqual(job_data['quantity'], '100')
        self.assertEqual(job_data['balance'], 500.0)
        
        # Check second job details
        job_data = data['jobs'][1]
        self.assertEqual(job_data['size'], 'A3')
        self.assertEqual(job_data['paper'], 'Matte')
        self.assertEqual(job_data['quantity'], '200')
        self.assertEqual(job_data['balance'], 200.0)

    def test_get_user_jobs_api_no_user_id(self):
        """Test the get_user_jobs API endpoint with no user_id"""
        response = self.client.get(reverse('payments:get_user_jobs'))
        self.assertEqual(response.status_code, 400)
        
        data = response.json()
        self.assertEqual(data['error'], 'User ID is required')

    def test_get_user_jobs_api_nonexistent_user(self):
        """Test the get_user_jobs API endpoint with nonexistent user"""
        response = self.client.get(
            reverse('payments:get_user_jobs'),
            {'user_id': 'NONEXISTENT'}
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Should still be successful but with empty data
        self.assertTrue(data['success'])
        self.assertEqual(data['press_name'], '')
        self.assertEqual(data['customer_balance'], 0.0)
        self.assertEqual(len(data['jobs']), 0)
