"""Tests for the offers API."""
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer, OfferDetail
from profile_app.models import UserProfile

OFFER_TYPES = ['basic', 'standard', 'premium']
TEST_MEDIA_ROOT = tempfile.mkdtemp()


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


def create_offer(user, title='Logo Design', delivery_days=(3, 5, 7),
                 price=100):
    """Create an offer with basic, standard and premium package."""
    offer = Offer.objects.create(user=user, title=title, description='Test')
    for offer_type, days in zip(OFFER_TYPES, delivery_days):
        OfferDetail.objects.create(
            offer=offer, title=offer_type, revisions=1,
            delivery_time_in_days=days, price=price,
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

    def post_as_business(self):
        """Send the prepared offer data as the business user."""
        self.client.force_authenticate(user=self.business)
        return self.client.post(self.url, self.data, format='json')

    def test_business_user_can_create_offer(self):
        """A business user creates an offer with three packages."""
        response = self.post_as_business()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(OfferDetail.objects.count(), 3)
        self.assertEqual(Offer.objects.get().user, self.business)

    def test_customer_cannot_create_offer(self):
        """Customers are not allowed to create offers."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_without_token_returns_401(self):
        """Anonymous users cannot create offers."""
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_two_details_return_400(self):
        """An offer needs exactly three packages."""
        self.data['details'] = detail_payload()[:2]
        response = self.post_as_business()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_offer_type_returns_400(self):
        """Every package type may only appear once."""
        self.data['details'][2]['offer_type'] = 'basic'
        response = self.post_as_business()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_features_must_be_a_list(self):
        """Features sent as plain text are rejected."""
        self.data['details'][0]['features'] = 'Logo'
        response = self.post_as_business()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class OfferListTests(APITestCase):
    """Tests for GET /api/offers/ with filters."""

    def setUp(self):
        """Create three offers of two business users."""
        self.business = create_user('kevin', 'business')
        self.other = create_user('lisa', 'business')
        create_offer(self.business, 'Fast', (1, 2, 3), price=50)
        create_offer(self.business, 'Slow', (10, 12, 14), price=300)
        create_offer(self.other, 'Logo Shop', (20, 21, 22))
        self.url = reverse('offer-list')

    def get_titles(self, params):
        """Return the titles of the offers found with the given params."""
        response = self.client.get(self.url, params)
        return [offer['title'] for offer in response.data['results']]

    def test_list_is_public_and_paginated(self):
        """The list works without token and has pagination keys."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 3)
        self.assertIn('results', response.data)

    def test_list_item_contains_calculated_fields(self):
        """Every offer shows min_price, min_delivery_time and creator."""
        response = self.client.get(self.url, {'creator_id': self.other.id})
        offer = response.data['results'][0]
        self.assertEqual(offer['min_price'], '100.00')
        self.assertEqual(offer['min_delivery_time'], 20)
        self.assertEqual(offer['user_details']['username'], 'lisa')

    def test_filter_creator_id(self):
        """Only offers of the given business user are returned."""
        titles = self.get_titles({'creator_id': self.other.id})
        self.assertEqual(titles, ['Logo Shop'])

    def test_filter_max_delivery_time(self):
        """Only offers with a package delivered in time are returned."""
        titles = self.get_titles({'max_delivery_time': 5})
        self.assertEqual(titles, ['Fast'])

    def test_filter_min_price(self):
        """Only offers with a minimum price from 100 are returned."""
        titles = self.get_titles({'min_price': 100})
        self.assertCountEqual(titles, ['Slow', 'Logo Shop'])

    def test_search_in_title_and_description(self):
        """The search finds the word in the title."""
        titles = self.get_titles({'search': 'logo'})
        self.assertEqual(titles, ['Logo Shop'])

    def test_ordering_by_min_price(self):
        """The cheapest offer comes first."""
        titles = self.get_titles({'ordering': 'min_price'})
        self.assertEqual(titles, ['Fast', 'Logo Shop', 'Slow'])

    def test_page_contains_six_offers(self):
        """With more than six offers the rest moves to page two."""
        for number in range(4):
            create_offer(self.business, f'Extra {number}')
        response = self.client.get(self.url)
        self.assertEqual(len(response.data['results']), 6)
        self.assertIsNotNone(response.data['next'])

    def test_invalid_creator_id_returns_400(self):
        """A creator_id that is not a number is rejected."""
        response = self.client.get(self.url, {'creator_id': 'abc'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class OfferRetrieveTests(APITestCase):
    """Tests for GET /api/offers/<id>/."""

    def setUp(self):
        """Create an offer and a customer who looks at it."""
        self.offer = create_offer(create_user('kevin', 'business'))
        self.customer = create_user('andrey', 'customer')
        self.url = reverse('offer-detail', kwargs={'pk': self.offer.pk})

    def test_get_offer_with_token(self):
        """Logged-in users see the offer without user_details."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['min_price'], '100.00')
        self.assertNotIn('user_details', response.data)

    def test_get_offer_without_token_returns_401(self):
        """Anonymous users cannot open a single offer."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_offer_returns_404(self):
        """An offer that does not exist returns 404."""
        self.client.force_authenticate(user=self.customer)
        url = reverse('offer-detail', kwargs={'pk': 999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_put_is_not_allowed(self):
        """Offers can only be changed with PATCH."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.put(self.url, {}, format='json')
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )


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

    def test_owner_can_change_title(self):
        """The owner changes the title without sending the details."""
        self.client.force_authenticate(user=self.owner)
        data = {'title': 'Logo Deluxe'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.title, 'Logo Deluxe')

    def test_stranger_cannot_patch(self):
        """Only the creator of the offer may change it."""
        self.client.force_authenticate(user=self.stranger)
        data = {'title': 'Hacked'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_without_token_returns_401(self):
        """Anonymous users cannot change offers."""
        data = {'title': 'Hacked'}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_detail_without_offer_type_returns_400(self):
        """Without offer_type the package to change is unknown."""
        self.client.force_authenticate(user=self.owner)
        data = {'details': [{'price': 80}]}
        response = self.client.patch(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class OfferImageUploadTests(APITestCase):
    """Tests for uploading an offer image with PATCH (multipart)."""

    @classmethod
    def tearDownClass(cls):
        """Delete the temporary media folder after the tests."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_owner_can_upload_image(self):
        """The uploaded image is returned as URL."""
        owner = create_user('kevin', 'business')
        offer = create_offer(owner)
        self.client.force_authenticate(user=owner)
        image = SimpleUploadedFile('logo.png', b'image', 'image/png')
        url = reverse('offer-detail', kwargs={'pk': offer.pk})
        response = self.client.patch(url, {'image': image})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('/media/offer_images/', response.data['image'])


class OfferDeleteTests(APITestCase):
    """Tests for DELETE /api/offers/<id>/."""

    def setUp(self):
        """Create an offer and a second business user as stranger."""
        self.owner = create_user('kevin', 'business')
        self.stranger = create_user('lisa', 'business')
        self.offer = create_offer(self.owner)
        self.url = reverse('offer-detail', kwargs={'pk': self.offer.pk})

    def test_owner_can_delete_offer(self):
        """Deleting an offer also deletes its packages."""
        self.client.force_authenticate(user=self.owner)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Offer.objects.exists())
        self.assertFalse(OfferDetail.objects.exists())

    def test_stranger_cannot_delete_offer(self):
        """Only the creator of the offer may delete it."""
        self.client.force_authenticate(user=self.stranger)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class OfferDetailTests(APITestCase):
    """Tests for GET /api/offerdetails/<id>/."""

    def setUp(self):
        """Create an offer and remember its basic package."""
        offer = create_offer(create_user('kevin', 'business'))
        self.detail = offer.details.get(offer_type='basic')
        self.url = reverse('offerdetail-detail', kwargs={'pk': self.detail.pk})
        self.customer = create_user('andrey', 'customer')

    def test_get_offer_detail_with_token(self):
        """Logged-in users see all fields of a package."""
        self.client.force_authenticate(user=self.customer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['offer_type'], 'basic')

    def test_get_offer_detail_without_token_returns_401(self):
        """Anonymous users cannot open a package."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_offer_detail_returns_404(self):
        """A package that does not exist returns 404."""
        self.client.force_authenticate(user=self.customer)
        url = reverse('offerdetail-detail', kwargs={'pk': 999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
