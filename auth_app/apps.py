"""App configuration for the authentication app."""
from django.apps import AppConfig


class AuthAppConfig(AppConfig):
    """Registers the authentication app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'auth_app'
    verbose_name = 'Authentication'
