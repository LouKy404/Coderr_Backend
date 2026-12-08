"""API views for registration and login."""
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import LoginSerializer, RegistrationSerializer


def build_auth_response(user):
    """Return the token and user data as documented for auth endpoints."""
    token, _ = Token.objects.get_or_create(user=user)
    return {
        'token': token.key,
        'username': user.username,
        'email': user.email,
        'user_id': user.id,
    }


class RegistrationView(generics.GenericAPIView):
    """Register a new user and return an auth token."""

    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        """Create the user and respond with 201 and the token."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        data = build_auth_response(user)
        return Response(data, status=status.HTTP_201_CREATED)


class LoginView(generics.GenericAPIView):
    """Log a user in with username and password and return an auth token."""

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        """Check the credentials and respond with 200 and the token."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        data = build_auth_response(user)
        return Response(data, status=status.HTTP_200_OK)
