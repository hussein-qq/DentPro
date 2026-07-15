from django.test import TestCase
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.models import Group, Permission
from django.urls import reverse
from accounts.models import Clinic, CustomUser
from accounts.serializers import UnifiedUserSerializer

class AccountsTestCase(TestCase):
    def setUp(self):
        # Retrieve permissions that should exist from migrations and add to groups
        group_permissions = {
            'Manager': [
                ('patients', 'view_patient'),
                ('accounts', 'view_customuser'),
                ('accounts', 'can_manage_permissions'),
            ],
            'Doctor': [
                ('patients', 'view_patient'),
            ],
        }
        for group_name, perms in group_permissions.items():
            group, _ = Group.objects.get_or_create(name=group_name)
            for app_label, codename in perms:
                try:
                    perm = Permission.objects.get(content_type__app_label=app_label, codename=codename)
                    group.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass

    def test_clinic_registration_assigns_permissions(self):
        # Test clinic registration view
        url = reverse('accounts_web:clinic-register')
        data = {
            'clinic_name': 'Test Clinic',
            'clinic_email': 'clinic@test.com',
            'clinic_phone': '712345678',
            'manager_first_name': 'احمد محمد علي',  # 4 words total
            'manager_last_name': 'حسين',
            'manager_email': 'manager@test.com',
            'password': 'Password123',
            'password_confirm': 'Password123',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)  # Should redirect on success

        # Check user and clinic creation
        user = CustomUser.objects.get(email='manager@test.com')
        self.assertEqual(user.user_type, 'manager')
        self.assertIsNotNone(user.clinic)
        self.assertEqual(user.clinic.name, 'Test Clinic')

        # Check groups and permissions
        self.assertTrue(user.groups.filter(name='Manager').exists())
        self.assertTrue(user.has_perm('accounts.can_manage_permissions'))
        self.assertTrue(user.has_perm('patients.view_patient'))

        # Check authentication by email and username
        user_auth_email = authenticate(username='manager@test.com', password='Password123')
        self.assertIsNotNone(user_auth_email)
        self.assertEqual(user_auth_email, user)

        user_auth_username = authenticate(username=user.username, password='Password123')
        self.assertIsNotNone(user_auth_username)
        self.assertEqual(user_auth_username, user)

    def test_login_by_username_or_email(self):
        # Create a manager user
        user = CustomUser.objects.create_user(
            username='johndoe',
            email='john@example.com',
            user_type='manager'
        )
        user.set_password('mysecretpass')
        user.save()

        # Check authenticate with email
        auth_email = authenticate(username='john@example.com', password='mysecretpass')
        self.assertEqual(auth_email, user)

        # Check authenticate with username
        auth_username = authenticate(username='johndoe', password='mysecretpass')
        self.assertEqual(auth_username, user)

        # Check authenticate with case-insensitive username/email
        auth_email_upper = authenticate(username='JOHN@EXAMPLE.COM', password='mysecretpass')
        self.assertEqual(auth_email_upper, user)

        auth_username_upper = authenticate(username='JOHNDOE', password='mysecretpass')
        self.assertEqual(auth_username_upper, user)

    def test_serializer_assigns_group(self):
        # Test creating user via UnifiedUserSerializer
        data = {
            'username': 'serializer_user',
            'email': 'serializer@test.com',
            'first_name': 'احمد محمد محممد علي',
            'last_name': 'حسين',
            'user_type': 'doctor',
            'password': 'SecurePassword123',
            'password2': 'SecurePassword123',
            'profile': {
                'phone': '712345678',
                'gender': 'male',
            },
            'doctor_profile': {
                'specialization': 'Orthodontics',
                'license_number': 'LIC-998877',
                'revenue_share': 15.00
            }
        }
        serializer = UnifiedUserSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        # Check group assignment
        self.assertTrue(user.groups.filter(name='Doctor').exists())
        self.assertFalse(user.groups.filter(name='Manager').exists())
