from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from jobs.models import Job
from payments.models import Payment

User = get_user_model()

class DashboardViewTest(TestCase):
    def setUp(self):
        # Create test users
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass'
        )
        
        self.staff_user = User.objects.create_user(
            username='staff',
            email='staff@example.com',
            password='staffpass'
        )
        # Add staff user to Staff group
        from django.contrib.auth.models import Group
        staff_group, created = Group.objects.get_or_create(name='Staff')
        self.staff_user.groups.add(staff_group)
        
        self.customer_user = User.objects.create_user(
            username='customer',
            email='customer@example.com',
            password='customerpass'
        )
        
        # Create test jobs
        self.job1 = Job.objects.create(
            job_no='JOB001',
            date='2025-08-29',
            party_name='Test Customer',
            job_size='A4',
            paper='Glossy',
            quantity='100',
            total=5000,
            payment_type='Credit',
            job_details='Business Cards',
            received=3000,
            bal_amt=2000
        )
        
        self.job2 = Job.objects.create(
            job_no='JOB002',
            date='2025-08-29',
            party_name='Test Customer 2',
            job_size='A3',
            paper='Matte',
            quantity='50',
            total=3000,
            payment_type='Cash',
            job_details='Flyers',
            received=3000,
            bal_amt=0
        )
        
        # Create test payment
        self.payment = Payment.objects.create(
            user_id='CUST0001',
            recorded_by=self.admin_user,
            amount=1000,
            status='pending'
        )
        
        self.client = Client()

    def test_admin_dashboard_view(self):
        """Test that admin dashboard loads correctly"""
        self.client.login(username='admin', password='adminpass')
        response = self.client.get(reverse('accounts:dashboard_home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Welcome back')
        
        # Check context data
        self.assertIn('today_jobs', response.context)
        self.assertIn('completed_jobs', response.context)
        self.assertIn('pending_jobs', response.context)
        self.assertIn('today_revenue', response.context)
        self.assertIn('current_month_revenue', response.context)

    def test_staff_dashboard_view(self):
        """Test that staff dashboard loads correctly"""
        self.client.login(username='staff', password='staffpass')
        response = self.client.get(reverse('accounts:staff_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Welcome back')
        
        # Check context data
        self.assertIn('today_jobs', response.context)
        self.assertIn('completed_jobs', response.context)
        self.assertIn('pending_jobs', response.context)
        self.assertIn('today_revenue', response.context)
        self.assertIn('current_month_revenue', response.context)

    def test_customer_dashboard_view(self):
        """Test that customer dashboard loads correctly"""
        self.client.login(username='customer', password='customerpass')
        response = self.client.get(reverse('accounts:customer_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Welcome back')
        
        # Check context data
        self.assertIn('today_jobs', response.context)
        self.assertIn('completed_jobs', response.context)
        self.assertIn('pending_jobs', response.context)
        self.assertIn('today_revenue', response.context)
        self.assertIn('current_month_revenue', response.context)

    def test_dashboard_statistics_calculation(self):
        """Test that dashboard statistics are calculated correctly"""
        self.client.login(username='admin', password='adminpass')
        response = self.client.get(reverse('accounts:dashboard_home'))
        
        # Check that statistics are calculated correctly
        context = response.context
        self.assertEqual(context['total_jobs'], 2)
        self.assertEqual(context['today_jobs'], 2)
        self.assertEqual(context['completed_jobs'], 1)  # job2 has bal_amt=0
        self.assertEqual(context['pending_jobs'], 1)   # job1 has bal_amt>0
        self.assertEqual(context['today_revenue'], 8000)  # 5000 + 3000