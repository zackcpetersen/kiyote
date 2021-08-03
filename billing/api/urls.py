from django.urls import path

from billing.api import viewsets as billing_views

urlpatterns = [
    path('billing/partner-clients/', billing_views.PartnerClientBillingView.as_view()),
    path('billing/buyer-clients/', billing_views.BuyerClientBillingView.as_view())
]
