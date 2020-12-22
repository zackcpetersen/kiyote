from django.urls import path

from analytics.api import viewsets as analytics_views

urlpatterns = [
    path('analytics/', analytics_views.AnalyticsView.as_view())
]
