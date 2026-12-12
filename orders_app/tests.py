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

    def test_order_without_token_returns_401(self):
        """Anonymous users cannot place orders."""
        data = {'offer_detail_id': self.detail.id}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_offer_detail_returns_404(self):
        """Ordering a package that does not exist returns 404."""
        self.client.force_authenticate(user=self.customer)
        data = {'offer_detail_id': 999}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_missing_offer_detail_id_returns_400(self):
        """An order without offer_detail_id is rejected."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class OrderListTests(APITestCase):
    """Tests for GET /api/orders/."""

    def setUp(self):
        """Create two orders of two customers at the same business."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        other_customer = create_user('maria', 'customer')
        create_order(self.customer, self.business)
        create_order(other_customer, self.business)
        self.url = reverse('order-list')

    def test_customer_sees_only_own_orders(self):
        """A customer only gets their own orders."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_business_user_sees_received_orders(self):
        """A business user gets all orders they received."""
        self.client.force_authenticate(user=self.business)
        response = self.client.get(self.url)
        self.assertEqual(len(response.data), 2)

    def test_uninvolved_user_gets_empty_list(self):
        """A user without orders gets an empty list."""
        stranger = create_user('lisa', 'business')
        self.client.force_authenticate(user=stranger)
        response = self.client.get(self.url)
        self.assertEqual(response.data, [])

    def test_list_without_token_returns_401(self):
        """Anonymous users cannot see orders."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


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

    def test_other_business_user_cannot_change_status(self):
        """Only the business user of this order may change it."""
        stranger = create_user('lisa', 'business')
        self.client.force_authenticate(user=stranger)
        data = {'status': 'completed'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_status_returns_400(self):
        """Only in_progress, completed and cancelled are allowed."""
        self.client.force_authenticate(user=self.business)
        data = {'status': 'nope'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_order_returns_404(self):
        """Updating an order that does not exist returns 404."""
        self.client.force_authenticate(user=self.business)
        url = reverse('order-detail', kwargs={'pk': 999})
        response = self.client.patch(url, {'status': 'completed'})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class OrderDeleteTests(APITestCase):
    """Tests for DELETE /api/orders/<id>/."""

    def setUp(self):
        """Create an order and an admin user."""
        self.business = create_user('kevin', 'business')
        customer = create_user('andrey', 'customer')
        self.order = create_order(customer, self.business)
        self.admin = User.objects.create_superuser(
            username='admin', email='admin@test.de', password='pass1234'
        )
        self.url = reverse('order-detail', kwargs={'pk': self.order.pk})

    def test_admin_can_delete_order(self):
        """Admins (staff users) may delete orders."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Order.objects.exists())

    def test_business_user_cannot_delete_order(self):
        """Even the business user of the order may not delete it."""
        self.client.force_authenticate(user=self.business)
        response = self.client.delete(self.url)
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

    def count_url(self, name, user):
        """Build the URL of a count endpoint for the given user."""
        return reverse(name, kwargs={'business_user_id': user.id})

    def test_order_count_counts_only_running_orders(self):
        """Only orders with status in_progress are counted."""
        url = self.count_url('order-count', self.business)
        response = self.client.get(url)
        self.assertEqual(response.data, {'order_count': 1})

    def test_completed_order_count(self):
        """Only orders with status completed are counted."""
        url = self.count_url('completed-order-count', self.business)
        response = self.client.get(url)
        self.assertEqual(response.data, {'completed_order_count': 1})

    def test_count_for_customer_returns_404(self):
        """Counting only works for business users."""
        url = self.count_url('order-count', self.customer)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_count_without_token_returns_401(self):
        """Anonymous users cannot see the counts."""
        self.client.force_authenticate(user=None)
        url = self.count_url('order-count', self.business)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
