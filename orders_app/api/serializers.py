"""Serializers for orders."""
from django.shortcuts import get_object_or_404
from rest_framework import serializers

from offers_app.models import OfferDetail
from orders_app.models import Order

ORDER_FIELDS = [
    'id', 'customer_user', 'business_user', 'title', 'revisions',
    'delivery_time_in_days', 'price', 'features', 'offer_type', 'status',
    'created_at', 'updated_at',
]
COPIED_DETAIL_FIELDS = [
    'title', 'revisions', 'delivery_time_in_days', 'price', 'features',
    'offer_type',
]


class OrderSerializer(serializers.ModelSerializer):
    """Show an order; only the status can be changed."""

    class Meta:
        model = Order
        fields = ORDER_FIELDS
        read_only_fields = [
            field for field in ORDER_FIELDS if field != 'status'
        ]

    def validate(self, attrs):
        """Only the status may be sent when updating an order."""
        if set(self.initial_data) != {'status'}:
            raise serializers.ValidationError(
                'Only the field status can be updated.'
            )
        return attrs


class OrderCreateSerializer(serializers.ModelSerializer):
    """Create an order from an offer package (offer_detail_id)."""

    offer_detail_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Order
        fields = ORDER_FIELDS + ['offer_detail_id']
        read_only_fields = ORDER_FIELDS

    def create(self, validated_data):
        """Copy the data of the ordered package into a new order."""
        detail = get_object_or_404(
            OfferDetail.objects.select_related('offer'),
            pk=validated_data['offer_detail_id'],
        )
        copied_data = {
            field: getattr(detail, field) for field in COPIED_DETAIL_FIELDS
        }
        return Order.objects.create(
            customer_user=validated_data['customer_user'],
            business_user=detail.offer.user,
            **copied_data,
        )
