"""App configuration for the orders app."""
from django.apps import AppConfig


class OrdersAppConfig(AppConfig):
    """Registers the orders app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders_app'
    verbose_name = 'Orders'
