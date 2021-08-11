from django.urls import path

from billing.api import viewsets as billing_views

urlpatterns = [
    path('billing/partner-clients/', billing_views.PartnerClientBillingView.as_view()),
    path('billing/buyer-clients/', billing_views.BuyerClientBillingView.as_view()),
    path('billing/partner-contracts/invoice-export/', billing_views.PartnerContractInvoiceView.as_view()),
    path('billing/buyer-contracts/bill-export/', billing_views.BuyerContractBillView.as_view()),
    path('billing/partner-contracts/', billing_views.PartnerContractBillingView.as_view()),
    path('billing/buyer-contracts/', billing_views.BuyerContractBillingView.as_view()),
    path('billing/campaigns/', billing_views.CampaignBillingView.as_view()),
    path('billing/offer-contracts/', billing_views.OfferContractBillingView.as_view())
]
