from django.urls import path

from geos.api import viewsets as geo_views

urlpatterns = [
    path('geo-add-location/', geo_views.GeoAddLocationView.as_view()),
    path('geo-remove-location/', geo_views.GeoRemoveLocationView.as_view()),
    path('geo-download-locations/',
         geo_views.GeoDownloadLocationsView.as_view()),
    path('geo-search-locations/', geo_views.GeoSearchLocationsView.as_view()),
]
