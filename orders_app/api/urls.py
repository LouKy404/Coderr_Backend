"""URL routes of the orders API."""
from django.urls import path

from .views import (
    CompletedOrderCountView,
    OrderCountView,
    OrderListCreateView,
    OrderUpdateDestroyView,
)

urlpatterns = [
    path('orders/', OrderListCreateView.as_view(), name='order-list'),
    path(
        'orders/<int:pk>/',
        OrderUpdateDestroyView.as_view(),
        name='order-detail',
    ),
    path(
        'order-count/<int:business_user_id>/',
        OrderCountView.as_view(),
        name='order-count',
    ),
    path(
        'completed-order-count/<int:business_user_id>/',
        CompletedOrderCountView.as_view(),
        name='completed-order-count',
    ),
]
