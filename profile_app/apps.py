"""App configuration for the profile app."""
from django.apps import AppConfig


class ProfileAppConfig(AppConfig):
    """Registers the profile app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'profile_app'
    verbose_name = 'Profiles'
