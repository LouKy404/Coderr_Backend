"""API views for reviews."""
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import IsAuthenticated

from reviews_app.models import Review

from .filters import ReviewFilter
from .permissions import IsCustomerUserOrReadOnly, IsReviewer
from .serializers import ReviewSerializer, ReviewUpdateSerializer


class ReviewListCreateView(generics.ListCreateAPIView):
    """List reviews (filterable) and let customers write new ones."""

    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated, IsCustomerUserOrReadOnly]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ReviewFilter
    ordering_fields = ['updated_at', 'rating']

    def perform_create(self, serializer):
        """Save the logged-in user as author of the review."""
        serializer.save(reviewer=self.request.user)


class ReviewUpdateDestroyView(
    generics.UpdateAPIView, generics.DestroyAPIView
):
    """Let the reviewer change (PATCH) or delete their review."""

    queryset = Review.objects.all()
    serializer_class = ReviewUpdateSerializer
    permission_classes = [IsAuthenticated, IsReviewer]
    http_method_names = ['patch', 'delete']
