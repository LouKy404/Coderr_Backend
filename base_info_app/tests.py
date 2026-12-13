"""Tests for the base info API."""
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer
from profile_app.models import UserProfile
from reviews_app.models import Review


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


class BaseInfoTests(APITestCase):
    """Tests for GET /api/base-info/."""

    def setUp(self):
        """Prepare the URL of the endpoint."""
        self.url = reverse('base-info')

    def create_data(self):
        """Create two businesses, one customer, one offer, two reviews."""
        kevin = create_user('kevin', 'business')
        create_user('lisa', 'business')
        andrey = create_user('andrey', 'customer')
        Offer.objects.create(user=kevin, title='Logo', description='Test')
        Review.objects.create(business_user=kevin, reviewer=andrey, rating=4)
        maria = create_user('maria', 'customer')
        Review.objects.create(business_user=kevin, reviewer=maria, rating=5)

    def test_base_info_is_public(self):
        """The start page works without login."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_base_info_counts_data(self):
        """Counts only business profiles and rounds the average rating."""
        self.create_data()
        response = self.client.get(self.url)
        self.assertEqual(response.data, {
            'review_count': 2,
            'average_rating': 4.5,
            'business_profile_count': 2,
            'offer_count': 1,
        })

    def test_base_info_without_data_returns_zeros(self):
        """Without reviews the average rating is 0."""
        response = self.client.get(self.url)
        self.assertEqual(response.data['review_count'], 0)
        self.assertEqual(response.data['average_rating'], 0)

    def test_post_is_not_allowed(self):
        """The base info can only be read."""
        response = self.client.post(self.url, {})
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )
