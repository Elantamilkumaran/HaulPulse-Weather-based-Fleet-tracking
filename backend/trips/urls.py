"""Trips URL patterns."""

from django.urls import path
from .views import dashboard_summary_view, trip_detail_delete_view, trip_list_create_view

urlpatterns = [
    path("dashboard/", dashboard_summary_view, name="trips-dashboard"),
    path("", trip_list_create_view, name="trips-list-create"),
    path("<uuid:trip_id>/", trip_detail_delete_view, name="trips-detail-delete"),
]
