"""Tests for the registration and login endpoints."""
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class RegistrationTests(APITestCase):
    """Tests for POST /api/registration/."""

    def setUp(self):
        """Prepare the URL and valid registration data."""
        self.url = reverse('registration')
        self.data = {
            'username': 'max',
            'email': 'max@mail.de',
            'password': '654321',
            'repeated_password': '654321',
            'type': 'customer',
        }

    def post(self, **changes):
        """Send the registration data, optionally with changed fields."""
        return self.client.post(
            self.url, {**self.data, **changes}, format='json'
        )

    def test_valid_registration_returns_201_with_token(self):
        """A valid registration returns 201 and the documented fields."""
        response = self.post()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data), {'token', 'username', 'email', 'user_id'}
        )

    def test_registration_creates_user_profile_and_token(self):
        """User, profile and token are stored in the database."""
        response = self.post()
        user = User.objects.get(username='max')
        self.assertTrue(user.check_password('654321'))
        self.assertEqual(user.profile.type, 'customer')
        token = Token.objects.get(user=user)
        self.assertEqual(response.data['token'], token.key)

    def test_password_mismatch_returns_400(self):
        """Different passwords are rejected."""
        response = self.post(repeated_password='other123')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('repeated_password', response.data)

    def test_invalid_type_returns_400(self):
        """Only customer and business are valid profile types."""
        response = self.post(type='admin')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('type', response.data)

    def test_missing_email_returns_400(self):
        """The email address is required."""
        response = self.post(email='')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_duplicate_email_returns_400(self):
        """An email address can only be used once, ignoring case."""
        User.objects.create_user('anna', 'MAX@mail.de', '654321')
        response = self.post()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_duplicate_username_returns_400(self):
        """A username can only be used once."""
        User.objects.create_user('max', 'other@mail.de', '654321')
        response = self.post()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)


class LoginTests(APITestCase):
    """Tests for POST /api/login/."""

    def setUp(self):
        """Create a user that can log in."""
        self.url = reverse('login')
        self.user = User.objects.create_user(
            'max', 'max@mail.de', '654321'
        )

    def test_valid_login_returns_200_with_token(self):
        """Correct credentials return 200 and the user's token."""
        data = {'username': 'max', 'password': '654321'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user_id'], self.user.id)
        self.assertEqual(response.data['username'], 'max')
        self.assertTrue(Token.objects.filter(key=response.data['token']))

    def test_wrong_password_returns_400(self):
        """A wrong password is rejected."""
        data = {'username': 'max', 'password': 'wrong'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_user_returns_400(self):
        """An unknown username is rejected."""
        data = {'username': 'nobody', 'password': 'secret123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

