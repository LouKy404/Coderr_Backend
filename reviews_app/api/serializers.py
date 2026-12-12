"""Serializers for reviews."""
from rest_framework import serializers

from profile_app.models import UserProfile
from reviews_app.models import Review

REVIEW_FIELDS = [
    'id', 'business_user', 'reviewer', 'rating', 'description',
    'created_at', 'updated_at',
]


class ReviewSerializer(serializers.ModelSerializer):
    """Show reviews and let a customer write a new one."""

    class Meta:
        model = Review
        fields = REVIEW_FIELDS
        read_only_fields = ['id', 'reviewer', 'created_at', 'updated_at']

    def validate_business_user(self, value):
        """Only business users can be reviewed."""
        profile = getattr(value, 'profile', None)
        if profile is None or profile.type != UserProfile.BUSINESS:
            raise serializers.ValidationError(
                'Reviews can only be written for business users.'
            )
        return value

    def validate(self, attrs):
        """A customer may review each business user only once."""
        reviewer = self.context['request'].user
        already_reviewed = Review.objects.filter(
            business_user=attrs['business_user'], reviewer=reviewer
        ).exists()
        if already_reviewed:
            raise serializers.ValidationError(
                'You have already reviewed this business user.'
            )
        return attrs


class ReviewUpdateSerializer(serializers.ModelSerializer):
    """Let the reviewer change only rating and description."""

    class Meta:
        model = Review
        fields = REVIEW_FIELDS
        read_only_fields = [
            field for field in REVIEW_FIELDS
            if field not in ('rating', 'description')
        ]
