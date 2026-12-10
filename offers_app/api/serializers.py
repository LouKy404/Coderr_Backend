"""Serializers for offers and their packages (offer details)."""
from django.contrib.auth.models import User
from rest_framework import serializers

from offers_app.models import Offer, OfferDetail

REQUIRED_OFFER_TYPES = {
    OfferDetail.BASIC, OfferDetail.STANDARD, OfferDetail.PREMIUM
}


class OfferDetailSerializer(serializers.ModelSerializer):
    """All fields of one offer package."""

    features = serializers.ListField(child=serializers.CharField())

    class Meta:
        model = OfferDetail
        fields = [
            'id', 'title', 'revisions', 'delivery_time_in_days',
            'price', 'features', 'offer_type',
        ]


class OfferDetailLinkSerializer(serializers.HyperlinkedModelSerializer):
    """Short version of a package: only its id and its URL."""

    class Meta:
        model = OfferDetail
        fields = ['id', 'url']
        extra_kwargs = {'url': {'view_name': 'offerdetail-detail'}}


class UserDetailsSerializer(serializers.ModelSerializer):
    """Name and username of the user who created an offer."""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username']


class OfferSerializer(serializers.ModelSerializer):
    """Read view of a single offer with links to its packages."""

    details = OfferDetailLinkSerializer(many=True, read_only=True)
    min_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    min_delivery_time = serializers.IntegerField(read_only=True)

    class Meta:
        model = Offer
        fields = [
            'id', 'user', 'title', 'image', 'description', 'created_at',
            'updated_at', 'details', 'min_price', 'min_delivery_time',
        ]


class OfferListSerializer(OfferSerializer):
    """Read view of an offer in the list, including creator details."""

    user_details = UserDetailsSerializer(source='user', read_only=True)

    class Meta(OfferSerializer.Meta):
        fields = OfferSerializer.Meta.fields + ['user_details']


class OfferWriteSerializer(serializers.ModelSerializer):
    """Create an offer with its packages or update parts of it."""

    details = OfferDetailSerializer(many=True)

    class Meta:
        model = Offer
        fields = ['id', 'title', 'image', 'description', 'details']

    def validate_details(self, value):
        """Check the package types depending on create or update."""
        offer_types = [detail.get('offer_type') for detail in value]
        self.check_offer_types(offer_types)
        is_create = self.instance is None
        if is_create and set(offer_types) != REQUIRED_OFFER_TYPES:
            raise serializers.ValidationError(
                'An offer needs exactly the details basic, standard '
                'and premium.'
            )
        return value

    def check_offer_types(self, offer_types):
        """Every package needs an offer_type and each type only once."""
        if None in offer_types:
            raise serializers.ValidationError(
                'Every detail needs an offer_type.'
            )
        if len(offer_types) != len(set(offer_types)):
            raise serializers.ValidationError(
                'Every offer_type may only appear once.'
            )

    def create(self, validated_data):
        """Create the offer first, then its three packages."""
        details_data = validated_data.pop('details')
        offer = Offer.objects.create(**validated_data)
        for detail_data in details_data:
            OfferDetail.objects.create(offer=offer, **detail_data)
        return offer

    def update(self, instance, validated_data):
        """Update the sent packages (matched by offer_type), then the offer."""
        details_data = validated_data.pop('details', [])
        for detail_data in details_data:
            self.update_detail(instance, detail_data)
        return super().update(instance, validated_data)

    def update_detail(self, offer, detail_data):
        """Write the sent fields into the package with the same type."""
        detail = offer.details.get(offer_type=detail_data['offer_type'])
        for attr, value in detail_data.items():
            setattr(detail, attr, value)
        detail.save()
