"""API views for orders and order counts."""
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders_app.models import Order
from profile_app.models import UserProfile

from .permissions import IsCustomerUserOrReadOnly, IsOrderBusinessUserOrAdmin
from .serializers import OrderCreateSerializer, OrderSerializer


def count_orders(business_user_id, status):
    """Count the orders of a business user with the given status."""
    business_user = get_object_or_404(
        User, pk=business_user_id, profile__type=UserProfile.BUSINESS
    )
    return Order.objects.filter(
        business_user=business_user, status=status
    ).count()


class OrderListCreateView(generics.ListCreateAPIView):
    """List the own orders and let customers place new ones."""

    permission_classes = [IsAuthenticated, IsCustomerUserOrReadOnly]

    def get_queryset(self):
        """Return orders where the user is customer or business user."""
        user = self.request.user
        return Order.objects.filter(
            Q(customer_user=user) | Q(business_user=user)
        )

    def get_serializer_class(self):
        """Use the create serializer for POST, the read one for GET."""
        if self.request.method == 'POST':
            return OrderCreateSerializer
        return OrderSerializer

    def perform_create(self, serializer):
        """Save the logged-in user as customer of the order."""
        serializer.save(customer_user=self.request.user)


class OrderUpdateDestroyView(generics.UpdateAPIView, generics.DestroyAPIView):
    """Let the business user change the status, let admins delete."""

    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsOrderBusinessUserOrAdmin]
    http_method_names = ['patch', 'delete']


class OrderCountView(APIView):
    """Number of orders in progress of a business user."""

    permission_classes = [IsAuthenticated]

    def get(self, request, business_user_id):
        """Return the count of orders with status in_progress."""
        count = count_orders(business_user_id, Order.IN_PROGRESS)
        return Response({'order_count': count})


class CompletedOrderCountView(APIView):
    """Number of completed orders of a business user."""

    permission_classes = [IsAuthenticated]

    def get(self, request, business_user_id):
        """Return the count of orders with status completed."""
        count = count_orders(business_user_id, Order.COMPLETED)
        return Response({'completed_order_count': count})
