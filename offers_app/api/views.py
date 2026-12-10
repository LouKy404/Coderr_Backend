"""API views for offers and offer details."""
from django.db.models import Min
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated

from offers_app.models import Offer, OfferDetail

from .filters import OfferFilter
from .pagination import OfferPagination
from .permissions import IsBusinessUserOrReadOnly, IsOfferOwnerOrReadOnly
from .serializers import (
    OfferDetailSerializer,
    OfferListSerializer,
    OfferSerializer,
    OfferWriteSerializer,
)

OFFER_QUERYSET = Offer.objects.select_related('user').prefetch_related(
    'details'
).annotate(
    min_price=Min('details__price'),
    min_delivery_time=Min('details__delivery_time_in_days'),
).order_by('-updated_at')


class OfferListCreateView(generics.ListCreateAPIView):
    """List offers (public, filterable) and let business users create one."""

    queryset = OFFER_QUERYSET
    permission_classes = [IsBusinessUserOrReadOnly]
    pagination_class = OfferPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = OfferFilter
    search_fields = ['title', 'description']
    ordering_fields = ['updated_at', 'min_price']

    def get_serializer_class(self):
        """Use the write serializer for POST, the list one for GET."""
        if self.request.method == 'POST':
            return OfferWriteSerializer
        return OfferListSerializer

    def perform_create(self, serializer):
        """Save the logged-in user as creator of the offer."""
        serializer.save(user=self.request.user)


class OfferRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """Show one offer, let its owner update (PATCH) or delete it."""

    queryset = OFFER_QUERYSET
    permission_classes = [IsAuthenticated, IsOfferOwnerOrReadOnly]
    http_method_names = ['get', 'patch', 'delete']

    def get_serializer_class(self):
        """Use the write serializer for PATCH, the read one for GET."""
        if self.request.method == 'PATCH':
            return OfferWriteSerializer
        return OfferSerializer


class OfferDetailRetrieveView(generics.RetrieveAPIView):
    """Show all fields of one offer package."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]
