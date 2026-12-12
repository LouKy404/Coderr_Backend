"""Serializers for registration and login."""
from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from profile_app.models import UserProfile

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate registration data and create a new user with a profile."""

    repeated_password = serializers.CharField(write_only=True)
    type = serializers.ChoiceField(
        choices=UserProfile.TYPE_CHOICES, write_only=True
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'repeated_password', 'type']
        extra_kwargs = {
            'password': {'write_only': True}, 
            'email': {'required': True, 'allow_blank': False},
        }

    def validate(self, attrs):
        """Make sure both passwords are the same."""
        if attrs['password'] != attrs['repeated_password']:
            raise serializers.ValidationError(
                {'repeated_password': 'Passwords do not match.'}
            )
        return attrs

    def validate_email(self, value):
        """Make sure the email address is not used by another user."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Email already exists.')
        return value

    def create(self, validated_data):
        """Create the user and the profile of the chosen type."""
        validated_data.pop('repeated_password')
        profile_type = validated_data.pop('type')
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user, type=profile_type)
        return user


class LoginSerializer(serializers.Serializer):
    """Validate login credentials and return the matching user."""

    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate the user with username and password."""
        user = authenticate(
            username=attrs['username'], password=attrs['password']
        )
        if user is None:
            raise serializers.ValidationError('Invalid username or password.')
        attrs['user'] = user
        return attrs
