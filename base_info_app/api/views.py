"""API view with the key figures of the platform."""
from django.db.models import Avg
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offers_app.models import Offer
from profile_app.models import UserProfile
from reviews_app.models import Review


class BaseInfoView(APIView):
    """Key figures for the start page of the frontend.

    Public on purpose: the start page is visible without login.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        """Return review, business profile and offer statistics."""
        average = Review.objects.aggregate(avg=Avg('rating'))['avg'] or 0
        business_profiles = UserProfile.objects.filter(
            type=UserProfile.BUSINESS
        )
        return Response({
            'review_count': Review.objects.count(),
            'average_rating': round(average, 1),
            'business_profile_count': business_profiles.count(),
            'offer_count': Offer.objects.count(),
        })
