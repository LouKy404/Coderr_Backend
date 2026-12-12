"""Tests for the reviews API."""
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from profile_app.models import UserProfile
from reviews_app.models import Review


def create_user(username, profile_type):
    """Create a user together with its profile."""
    user = User.objects.create_user(
        username=username, email=f'{username}@test.de', password='pass1234'
    )
    UserProfile.objects.create(user=user, type=profile_type)
    return user


def create_review(business_user, reviewer, rating=4):
    """Create a review directly in the database."""
    return Review.objects.create(
        business_user=business_user, reviewer=reviewer,
        rating=rating, description='Good work',
    )


class ReviewCreateTests(APITestCase):
    """Tests for POST /api/reviews/."""

    def setUp(self):
        """Create a business user and a customer who reviews."""
        self.business = create_user('kevin', 'business')
        self.customer = create_user('andrey', 'customer')
        self.url = reverse('review-list')
        self.data = {
            'business_user': self.business.id, 'rating': 5,
            'description': 'Great',
        }

    def post_as(self, user):
        """Send the prepared review data as the given user."""
        self.client.force_authenticate(user=user)
        return self.client.post(self.url, self.data, format='json')

    def test_customer_can_create_review(self):
        """The logged-in customer is saved as reviewer."""
        response = self.post_as(self.customer)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['reviewer'], self.customer.id)
        self.assertEqual(response.data['rating'], 5)

    def test_business_user_cannot_create_review(self):
        """Business users are not allowed to write reviews."""
        response = self.post_as(self.business)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_without_token_returns_401(self):
        """Anonymous users cannot write reviews."""
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_second_review_for_same_business_returns_400(self):
        """A customer may review a business user only once."""
        create_review(self.business, self.customer)
        response = self.post_as(self.customer)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rating_above_five_returns_400(self):
        """The rating must be between 1 and 5."""
        self.data['rating'] = 6
        response = self.post_as(self.customer)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_review_for_customer_returns_400(self):
        """Only business users can be reviewed."""
        other_customer = create_user('maria', 'customer')
        self.data['business_user'] = other_customer.id
        response = self.post_as(self.customer)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_business_user_returns_400(self):
        """A review without business_user is rejected."""
        del self.data['business_user']
        response = self.post_as(self.customer)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ReviewListTests(APITestCase):
    """Tests for GET /api/reviews/ with filters and ordering."""

    def setUp(self):
        """Create three reviews of two customers for two businesses."""
        self.kevin = create_user('kevin', 'business')
        lisa = create_user('lisa', 'business')
        self.andrey = create_user('andrey', 'customer')
        maria = create_user('maria', 'customer')
        create_review(self.kevin, self.andrey, rating=2)
        create_review(self.kevin, maria, rating=5)
        create_review(lisa, self.andrey, rating=4)
        self.client.force_authenticate(user=self.andrey)
        self.url = reverse('review-list')

    def get_ratings(self, params):
        """Return the ratings of the reviews found with the given params."""
        response = self.client.get(self.url, params)
        return [review['rating'] for review in response.data]

    def test_list_is_plain_list(self):
        """The list has no pagination and contains all reviews."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_filter_business_user_id(self):
        """Only reviews about the given business user are returned."""
        ratings = self.get_ratings({'business_user_id': self.kevin.id})
        self.assertCountEqual(ratings, [2, 5])

    def test_filter_reviewer_id(self):
        """Only reviews written by the given customer are returned."""
        ratings = self.get_ratings({'reviewer_id': self.andrey.id})
        self.assertCountEqual(ratings, [2, 4])

    def test_ordering_by_rating(self):
        """With -rating the best review comes first."""
        ratings = self.get_ratings({'ordering': '-rating'})
        self.assertEqual(ratings, [5, 4, 2])

    def test_list_without_token_returns_401(self):
        """Anonymous users cannot see reviews."""
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ReviewUpdateTests(APITestCase):
    """Tests for PATCH /api/reviews/<id>/."""

    def setUp(self):
        """Create a review and a second customer as stranger."""
        self.business = create_user('kevin', 'business')
        self.reviewer = create_user('andrey', 'customer')
        self.stranger = create_user('maria', 'customer')
        self.review = create_review(self.business, self.reviewer)
        self.url = reverse('review-detail', kwargs={'pk': self.review.pk})

    def patch_as(self, user, data):
        """Send a PATCH request to the review as the given user."""
        self.client.force_authenticate(user=user)
        return self.client.patch(self.url, data, format='json')

    def test_reviewer_can_update_review(self):
        """The author changes rating and description."""
        data = {'rating': 1, 'description': 'Changed my mind'}
        response = self.patch_as(self.reviewer, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 1)
        self.assertEqual(self.review.description, 'Changed my mind')

    def test_business_user_cannot_be_changed(self):
        """The rated business user stays the same."""
        other_business = create_user('lisa', 'business')
        data = {'business_user': other_business.id}
        response = self.patch_as(self.reviewer, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.review.refresh_from_db()
        self.assertEqual(self.review.business_user, self.business)

    def test_stranger_cannot_update_review(self):
        """Only the author may change the review."""
        response = self.patch_as(self.stranger, {'rating': 1})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_without_token_returns_401(self):
        """Anonymous users cannot change reviews."""
        response = self.client.patch(self.url, {'rating': 1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rating_zero_returns_400(self):
        """The rating must be between 1 and 5."""
        response = self.patch_as(self.reviewer, {'rating': 0})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_review_returns_404(self):
        """A review that does not exist returns 404."""
        self.client.force_authenticate(user=self.reviewer)
        url = reverse('review-detail', kwargs={'pk': 999})
        response = self.client.patch(url, {'rating': 1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ReviewDeleteTests(APITestCase):
    """Tests for DELETE /api/reviews/<id>/."""

    def setUp(self):
        """Create a review of a customer about a business user."""
        self.business = create_user('kevin', 'business')
        self.reviewer = create_user('andrey', 'customer')
        review = create_review(self.business, self.reviewer)
        self.url = reverse('review-detail', kwargs={'pk': review.pk})

    def test_reviewer_can_delete_review(self):
        """The author may delete the review."""
        self.client.force_authenticate(user=self.reviewer)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Review.objects.exists())

    def test_reviewed_business_cannot_delete_review(self):
        """The rated business user cannot remove the review."""
        self.client.force_authenticate(user=self.business)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
