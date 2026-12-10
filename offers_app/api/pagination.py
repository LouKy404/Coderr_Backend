"""Pagination for the offer list."""
from rest_framework.pagination import PageNumberPagination


class OfferPagination(PageNumberPagination):
    """Six offers per page (like PAGE_SIZE in the frontend config)."""

    page_size = 6
    page_size_query_param = 'page_size'
