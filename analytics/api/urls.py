from django.urls import path

from analytics.api import viewsets as analytics_views

urlpatterns = [
    path('analytics/buyer-clients/', analytics_views.BuyerClientAnalyticsView.as_view()),
    path('analytics/buyer-contracts/', analytics_views.BuyerContractAnalyticsView.as_view()),
    path('analytics/offers/', analytics_views.OfferAnalyticsView.as_view())
]
