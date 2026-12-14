"""Serializers for the profile endpoints."""
from django.contrib.auth import get_user_model
from rest_framework import serializers

from profile_app.models import UserProfile

User = get_user_model()


class ProfileDetailSerializer(serializers.ModelSerializer):
    """Full profile including the related user data, used for GET and PATCH."""

    username = serializers.CharField(source='user.username', read_only=True)
    first_name = serializers.CharField(
        source='user.first_name', required=False, allow_blank=True
    )
    last_name = serializers.CharField(
        source='user.last_name', required=False, allow_blank=True
    )
    email = serializers.EmailField(source='user.email', required=False)

    class Meta:
        model = UserProfile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours', 'type',
            'email', 'created_at',
        ]
        read_only_fields = ['user', 'type', 'created_at']

    def validate_email(self, value):
        """Make sure no other user already uses the email address."""
        users = User.objects.filter(email__iexact=value)
        if users.exclude(pk=self.instance.user_id).exists():
            raise serializers.ValidationError('Email already exists.')
        return value

    def update(self, instance, validated_data):
        """Save the user fields on the user and the rest on the profile."""
        user_data = validated_data.pop('user', {})
        for attr, value in user_data.items():
            setattr(instance.user, attr, value)
        instance.user.save()
        return super().update(instance, validated_data)


class BusinessProfileListSerializer(serializers.ModelSerializer):
    """Profile representation for the list of business users."""

    username = serializers.CharField(source='user.username', read_only=True)
    first_name = serializers.CharField(
        source='user.first_name', read_only=True
    )
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours', 'type',
        ]


class CustomerProfileListSerializer(BusinessProfileListSerializer):
    """Profile representation for the list of customer users."""

    uploaded_at = serializers.DateTimeField(
        source='created_at', read_only=True
    )

    class Meta(BusinessProfileListSerializer.Meta):
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file',
            'uploaded_at', 'type',
        ]
