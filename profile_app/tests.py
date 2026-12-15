"""Tests for the profile API."""
import shutil
import tempfile
from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from profile_app.models import UserProfile

TEST_MEDIA_ROOT = tempfile.mkdtemp()
FIXED_CREATED_AT = datetime(
    2023, 1, 1, 12, 0, 0, 123456, tzinfo=timezone.utc
)
EXPECTED_DATE = '2023-01-01T12:00:00Z'


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


class ProfileRetrieveTests(APITestCase):
    """Tests for GET /api/profile/<user_id>/."""

    def setUp(self):
        """Create a business owner and a customer as visitor."""
        self.owner = create_user('kevin', 'business')
        self.visitor = create_user('andrey', 'customer')
        self.url = reverse('profile-detail', kwargs={'pk': self.owner.pk})

    def test_owner_can_get_own_profile(self):
        """The owner sees the profile with the user data."""
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'kevin')
        self.assertEqual(response.data['type'], 'business')

    def test_other_user_can_read_profile(self):
        """Every logged-in user may look at other profiles."""
        self.client.force_authenticate(user=self.visitor)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_created_at_uses_utc_format(self):
        """created_at is returned in UTC"""
        UserProfile.objects.update(created_at=FIXED_CREATED_AT)
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.data['created_at'], EXPECTED_DATE)

    def test_get_without_token_returns_401(self):
        """Anonymous users cannot see profiles."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_profile_returns_404(self):
        """A profile that does not exist returns 404."""
        self.client.force_authenticate(user=self.owner)
        url = reverse('profile-detail', kwargs={'pk': 999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ProfileUpdateTests(APITestCase):
    """Tests for PATCH /api/profile/<user_id>/."""

    def setUp(self):
        """Create a business owner and a customer as stranger."""
        self.owner = create_user('kevin', 'business')
        self.stranger = create_user('andrey', 'customer')
        self.url = reverse('profile-detail', kwargs={'pk': self.owner.pk})

    def patch_as(self, user, data):
        """Send a PATCH request to the owner's profile as the given user."""
        self.client.force_authenticate(user=user)
        return self.client.patch(self.url, data, format='json')

    def test_owner_can_update_profile_and_user_fields(self):
        """Profile fields and user fields (first_name) are saved."""
        data = {'first_name': 'Kevin', 'location': 'Berlin'}
        response = self.patch_as(self.owner, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.first_name, 'Kevin')
        self.assertEqual(self.owner.profile.location, 'Berlin')

    def test_owner_can_change_email(self):
        """The email is saved on the user model."""
        response = self.patch_as(self.owner, {'email': 'new@test.de'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.email, 'new@test.de')

    def test_type_cannot_be_changed(self):
        """The profile type is read-only and stays the same."""
        response = self.patch_as(self.owner, {'type': 'customer'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.type, UserProfile.BUSINESS)

    def test_stranger_cannot_update_profile(self):
        """Only the owner may change the profile."""
        response = self.patch_as(self.stranger, {'location': 'Hamburg'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_without_token_returns_401(self):
        """Anonymous users cannot change profiles."""
        data = {'location': 'Hamburg'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_duplicate_email_returns_400(self):
        """The email of another user cannot be used."""
        response = self.patch_as(self.owner, {'email': 'andrey@test.de'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_email_returns_400(self):
        """An email without @ is rejected."""
        response = self.patch_as(self.owner, {'email': 'no-email'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_is_not_allowed(self):
        """Profiles can only be changed with PATCH."""
        self.client.force_authenticate(user=self.owner)
        response = self.client.put(self.url, {}, format='json')
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProfilePictureUploadTests(APITestCase):
    """Tests for uploading a profile picture with PATCH (multipart)."""

    @classmethod
    def tearDownClass(cls):
        """Delete the temporary media folder after the tests."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_owner_can_upload_picture(self):
        """The uploaded picture is returned as URL."""
        owner = create_user('kevin', 'business')
        self.client.force_authenticate(user=owner)
        picture = SimpleUploadedFile('me.png', b'image', 'image/png')
        url = reverse('profile-detail', kwargs={'pk': owner.pk})
        response = self.client.patch(url, {'file': picture})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('/media/profile_pictures/', response.data['file'])


class ProfileListTests(APITestCase):
    """Tests for the business and customer profile lists."""

    def setUp(self):
        """Create one business and one customer user."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')

    def test_business_list_contains_only_business_profiles(self):
        """The business list is a plain list of business profiles."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.get(reverse('business-profile-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['username'], 'kevin')

    def test_customer_list_contains_only_customer_profiles(self):
        """The customer list is a plain list of customer profiles."""
        self.client.force_authenticate(user=self.business)
        response = self.client.get(reverse('customer-profile-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['username'], 'andrey')

    def test_customer_list_has_uploaded_at_in_utc_format(self):
        """uploaded_at is returned in UTC"""
        UserProfile.objects.update(created_at=FIXED_CREATED_AT)
        self.client.force_authenticate(user=self.business)
        response = self.client.get(reverse('customer-profile-list'))
        self.assertEqual(response.data[0]['uploaded_at'], EXPECTED_DATE)

    def test_lists_without_token_return_401(self):
        """Anonymous users cannot see the profile lists."""
        for name in ['business-profile-list', 'customer-profile-list']:
            response = self.client.get(reverse(name))
            self.assertEqual(
                response.status_code, status.HTTP_401_UNAUTHORIZED
            )
