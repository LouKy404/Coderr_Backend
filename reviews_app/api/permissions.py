"""Custom permissions for the reviews API."""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from profile_app.models import UserProfile


class IsCustomerUserOrReadOnly(BasePermission):
    """Everyone logged in may read, only customers may write reviews."""

    def has_permission(self, request, view):
        """Allow reading always, creating only for customer profiles."""
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(
            hasattr(user, 'profile')
            and user.profile.type == UserProfile.CUSTOMER
        )


class IsReviewer(BasePermission):
    """Only the author of a review may change or delete it."""

    def has_object_permission(self, request, view, obj):
        """Allow access only for the reviewer of this review."""
        return obj.reviewer == request.user
