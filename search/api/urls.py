from django.urls import path
from rest_framework import routers

from search.api import viewsets as search_views

router = routers.DefaultRouter()

router.register(r'parent-searches', search_views.ParentSearchViewSet)
router.register(r'internal-searches', search_views.InternalSearchViewSet)


urlpatterns = [
    path('search/', search_views.SearchView.as_view()),
    path('search/complete-offer/', search_views.CompleteOfferContent.as_view()),
    path('search/offer-why/', search_views.OfferWhyView.as_view()),
    path('search/typeform/offer-why', search_views.TypeFormOfferWhyView.as_view()),
    path('search/typeform/', search_views.TypeformSubmitView.as_view())
]
