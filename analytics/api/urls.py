from django.urls import path

from analytics.api import viewsets as analytics_views

urlpatterns = [
    path('analytics/partner-clients/', analytics_views.PartnerClientAnalyticsView.as_view()),
    path('analytics/buyer-clients/', analytics_views.BuyerClientAnalyticsView.as_view()),
    path('analytics/integration-clients/', analytics_views.IntegrationClientAnalyticsView.as_view()),
    path('analytics/partner-contracts/', analytics_views.PartnerContractAnalyticsView.as_view()),
    path('analytics/buyer-contracts/', analytics_views.BuyerContractAnalyticsView.as_view()),
    path('analytics/integration-contracts/', analytics_views.IntegrationContractAnalyticsView.as_view()),
    path('analytics/campaigns/', analytics_views.CampaignAnalyticsView.as_view()),
    path('analytics/offer-contracts/', analytics_views.OfferContractAnalyticsView.as_view()),
    path('analytics/leads/', analytics_views.LeadAnalyticsView.as_view()),
    path('analytics/lead-search/', analytics_views.LeadSearchView.as_view()),
    path('dashboard/integration-contracts/', analytics_views.DashboardIntegrationContractView.as_view()),
    path('dashboard/buyer-contracts/', analytics_views.DashboardBuyerContractView.as_view()),
    path('dashboard/partner-contracts/', analytics_views.DashboardPartnerContractView.as_view())
]
