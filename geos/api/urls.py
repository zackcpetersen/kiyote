from django.urls import path

from geos.api import viewsets as geo_views

urlpatterns = [
    path('geo-add-locations/', geo_views.GeoAddLocationView.as_view()),
    path('geo-remove-locations/', geo_views.GeoRemoveLocationView.as_view()),
    path('geo-download-locations/',
         geo_views.GeoDownloadLocationsView.as_view()),
    path('geo-search-locations/', geo_views.GeoSearchLocationsView.as_view()),
    path('geo-get-inherited-location-contracts/',
         geo_views.GeoGetInheritedLocationContractsView.as_view()),
]
