"""App configuration for the reviews app."""
from django.apps import AppConfig


class ReviewsAppConfig(AppConfig):
    """Registers the reviews app with Django."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'reviews_app'
    verbose_name = 'Reviews'
