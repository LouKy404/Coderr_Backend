"""URL routes of the base info API."""
from django.urls import path

from .views import BaseInfoView

urlpatterns = [
    path('base-info/', BaseInfoView.as_view(), name='base-info'),
]
