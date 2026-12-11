"""Tests for the orders API."""
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer, OfferDetail
from orders_app.models import Order
from profile_app.models import UserProfile


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


def create_offer_detail(business_user):
    """Create an offer with one basic package and return the package."""
    offer = Offer.objects.create(
        user=business_user, title='Logo Design', description='Test'
    )
    return OfferDetail.objects.create(
        offer=offer, title='Basic Logo', revisions=3,
        delivery_time_in_days=5, price=150, features=['Logo'],
        offer_type='basic',
    )


def create_order(customer, business, order_status=Order.IN_PROGRESS):
    """Create an order directly in the database."""
    return Order.objects.create(
        customer_user=customer, business_user=business, title='Logo',
        revisions=1, delivery_time_in_days=5, price=100,
        features=['Logo'], offer_type='basic', status=order_status,
    )


class OrderCreateTests(APITestCase):
    """Tests for POST /api/orders/."""

    def setUp(self):
        """Create a business user with a package and a customer."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        self.detail = create_offer_detail(self.business)
        self.url = reverse('order-list')

    def test_customer_can_order_package(self):
        """The package data is copied into the new order."""
        self.client.force_authenticate(user=self.customer)
        data = {'offer_detail_id': self.detail.id}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Basic Logo')
        self.assertEqual(response.data['business_user'], self.business.id)
        self.assertEqual(response.data['status'], 'in_progress')

    def test_business_user_cannot_order(self):
        """Business users are not allowed to place orders."""
        self.client.force_authenticate(user=self.business)
        data = {'offer_detail_id': self.detail.id}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class OrderUpdateTests(APITestCase):
    """Tests for PATCH /api/orders/<id>/."""

    def setUp(self):
        """Create an order between a customer and a business user."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        self.order = create_order(self.customer, self.business)
        self.url = reverse('order-detail', kwargs={'pk': self.order.pk})

    def test_business_user_can_complete_order(self):
        """The business user of the order changes the status."""
        self.client.force_authenticate(user=self.business)
        data = {'status': 'completed'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.COMPLETED)

    def test_customer_cannot_change_status(self):
        """The customer of the order must not change the status."""
        self.client.force_authenticate(user=self.customer)
        data = {'status': 'completed'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class OrderCountTests(APITestCase):
    """Tests for the order count endpoints."""

    def setUp(self):
        """Create one running and one completed order."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        create_order(self.customer, self.business)
        create_order(self.customer, self.business, Order.COMPLETED)
        self.client.force_authenticate(user=self.customer)
