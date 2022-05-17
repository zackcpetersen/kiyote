from django.urls import path
from leads.api import viewsets as leads_views
from rest_framework import routers

from leads.api import viewsets as lead_views

router = routers.DefaultRouter()

router.register(r'buyer-group-transactions', leads_views.BuyerGroupTransactionViewset)
router.register(r'cap-transactions', leads_views.CapTransactionViewset)
router.register(r'channel-transactions', leads_views.ChannelTransactionViewset)
router.register(r'delivery-transactions', leads_views.DeliveryTransactionViewset)
router.register(r'duplicate-transactions', leads_views.DuplicateTransactionViewset)
router.register(r'form-transactions', leads_views.FormTransactionViewset)
router.register(r'geo-transactions', leads_views.GeoTransactionViewset)
router.register(r'leads', lead_views.LeadRetrieveUpdateViewSet)
router.register(r'ping-back-transactions', leads_views.PingBackTransactionViewset)
router.register(r'reasons', lead_views.ReasonViewSet)
router.register(r'reason-mapping', lead_views.ReasonMappingViewSet)
router.register(r'regex-piece', lead_views.RegexPieceViewSet)
router.register(r'suppression-transactions', leads_views.SuppressionTransactionViewset)
router.register(r'revenue-transactions', leads_views.RevenueTransactionViewset)
router.register(r'test-email-transactions', leads_views.TestLeadTransactionViewset)
router.register(r'transactions', leads_views.TransactionViewSet)
router.register(r'lead-comments', leads_views.LeadCommentViewset)


urlpatterns = [
    path('submit/', leads_views.SubmissionView.as_view()),
    path('direct-submit/', leads_views.DirectSubmissionView.as_view()),
    path('restart-stages/', leads_views.RestartStagesView.as_view()),
    path('reason-mapping-regex-piece/', leads_views.ReasonMappingRegexPieceView.as_view()),
    path('lookup-by-phone/', leads_views.LookupByPhone.as_view()),
    path('bulk-update-leads/', leads_views.BulkUpdateLeadView.as_view()),
    path('formatted-offer/', leads_views.FormattedOfferView.as_view())
]
