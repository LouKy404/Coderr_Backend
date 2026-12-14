"""Custom permissions for the orders API."""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from profile_app.models import UserProfile


class IsCustomerUserOrReadOnly(BasePermission):
    """Everyone logged in may read, only customers may place orders."""

    def has_permission(self, request, view):
        """Allow reading always, creating only for customer profiles."""
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(
            hasattr(user, 'profile')
            and user.profile.type == UserProfile.CUSTOMER
        )


class IsOrderBusinessUser(BasePermission):
    """Only the business user of an order may change its status."""

    def has_object_permission(self, request, view, obj):
        """Allow access only for the business user of this order."""
        return obj.business_user == request.user
