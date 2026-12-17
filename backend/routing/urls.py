"""Routing URL patterns."""

from django.urls import path
from .views import geocode_view, reverse_geocode_view

urlpatterns = [
    path("geocode/", geocode_view, name="routing-geocode"),
    path("reverse-geocode/", reverse_geocode_view, name="routing-reverse-geocode"),
]
