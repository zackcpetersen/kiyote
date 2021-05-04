from django.urls import path
from search.api import viewsets as search_views


urlpatterns = [
    path('search/', search_views.SearchView.as_view()),
    path('search/complete-offer/<offer_id>/',
         search_views.CompleteOfferContent.as_view())
]
