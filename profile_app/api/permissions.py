"""Permissions for the profile endpoints."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsProfileOwnerOrReadOnly(BasePermission):
    """Everyone may read a profile, only its owner may change it."""

    def has_object_permission(self, request, view, obj):
        """Allow safe methods for all, changes only for the profile owner."""
        if request.method in SAFE_METHODS:
            return True
        return obj.user == request.user
