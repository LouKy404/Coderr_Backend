"""Custom permissions for the offers API."""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from profile_app.models import UserProfile


class IsBusinessUserOrReadOnly(BasePermission):
    """Everyone may read, only business users may create offers."""

    def has_permission(self, request, view):
        """Allow reading always, writing only for business profiles."""
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(
            user.is_authenticated
            and hasattr(user, 'profile')
            and user.profile.type == UserProfile.BUSINESS
        )


class IsOfferOwnerOrReadOnly(BasePermission):
    """Only the creator of an offer may change or delete it."""

    def has_object_permission(self, request, view, obj):
        """Allow reading always, writing only for the offer owner."""
        if request.method in SAFE_METHODS:
            return True
        return obj.user == request.user
