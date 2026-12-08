"""App configuration for the offers app."""
from django.apps import AppConfig


class OffersAppConfig(AppConfig):
    """Registers the offers app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'offers_app'
    verbose_name = 'Offers'
