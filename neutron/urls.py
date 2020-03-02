"""neutron URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.urls import path, include

from rest_framework import routers

from forms.api import viewsets as form_views
from buyers.api import viewsets as buyer_views
from clients.api import viewsets as client_views
from organizations.api import viewsets as organization_views
from partners.api import viewsets as partner_views

router = routers.DefaultRouter()
router.register(r'forms', form_views.FormViewSet)
router.register(r'offers', buyer_views.OfferViewSet)
router.register(r'buyers', buyer_views.BuyerContractViewSet)
router.register(r'organizations', organization_views.OrganizationViewSet)
router.register(r'partners', partner_views.PartnerContractViewSet)
router.register(r'campaigns', partner_views.CampaignViewSet)
router.register(r'clients', client_views.ClientViewSet)




urlpatterns = [
    path('', include(router.urls)),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework'))
]

urlpatterns = [
    path('admin/', admin.site.urls),
] + urlpatterns

# if settings.DEBUG:
#     import debug_toolbar
#     urlpatterns = [
#         path('__debug__/', include(debug_toolbar.urls)),
#     ] + urlpatterns
