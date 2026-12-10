from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer, OfferDetail
from profile_app.models import UserProfile

OFFER_TYPES = ['basic', 'standard', 'premium']


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


def create_offer(user, title='Logo Design', delivery_days=(3, 5, 7)):
    """Create an offer with basic, standard and premium package."""
    offer = Offer.objects.create(user=user, title=title, description='Test')
    for offer_type, days in zip(OFFER_TYPES, delivery_days):
        OfferDetail.objects.create(
            offer=offer, title=offer_type, revisions=1,
            delivery_time_in_days=days, price=100,
            features=['Logo'], offer_type=offer_type,
        )
    return offer


def detail_payload():
    """Return the three packages as the frontend sends them."""
    return [
        {'title': t, 'revisions': 1, 'delivery_time_in_days': 5,
         'price': 100, 'features': ['Logo'], 'offer_type': t}
        for t in OFFER_TYPES
    ]


class OfferCreateTests(APITestCase):
    """Tests for POST /api/offers/."""

    def setUp(self):
        """Create one business and one customer user."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        self.url = reverse('offer-list')
        self.data = {
            'title': 'Logo Design', 'description': 'Test',
            'details': detail_payload(),
        }

    def test_business_user_can_create_offer(self):
        """A business user creates an offer with three packages."""
        self.client.force_authenticate(user=self.business)
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(OfferDetail.objects.count(), 3)
        self.assertEqual(Offer.objects.get().user, self.business)

    def test_customer_cannot_create_offer(self):
        """Customers are not allowed to create offers."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class OfferListTests(APITestCase):
    """Tests for GET /api/offers/ with filters."""

    def setUp(self):
        """Create a fast and a slow offer of the same business user."""
        business = create_user('kevin', 'business')
        create_offer(business, title='Fast', delivery_days=(1, 2, 3))
        create_offer(business, title='Slow', delivery_days=(10, 12, 14))
        self.url = reverse('offer-list')

    def test_filter_max_delivery_time(self):
        """Only offers with a package delivered in time are returned."""
        response = self.client.get(self.url, {'max_delivery_time': 5})
        titles = [offer['title'] for offer in response.data['results']]
        self.assertEqual(titles, ['Fast'])


class OfferUpdateTests(APITestCase):
    """Tests for PATCH /api/offers/<id>/."""

    def setUp(self):
        """Create an offer and a second business user as stranger."""
        self.owner = create_user('kevin', 'business')
        self.stranger = create_user('lisa', 'business')
        self.offer = create_offer(self.owner)
        self.url = reverse('offer-detail', kwargs={'pk': self.offer.pk})

    def test_patch_changes_only_sent_package(self):
        """Only the basic package changes, the others stay the same."""
        self.client.force_authenticate(user=self.owner)
        data = {'details': [{'offer_type': 'basic', 'price': 80}]}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        basic = self.offer.details.get(offer_type='basic')
        premium = self.offer.details.get(offer_type='premium')
        self.assertEqual(basic.price, 80)
        self.assertEqual(premium.price, 100)