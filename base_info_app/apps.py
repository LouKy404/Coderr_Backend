"""App configuration for the base info app."""
from django.apps import AppConfig


class BaseInfoAppConfig(AppConfig):
    """Registers the base info app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'base_info_app'
    verbose_name = 'Base Info'
