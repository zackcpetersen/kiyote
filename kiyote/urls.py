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
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework import routers
from rest_framework.schemas import get_schema_view

from accounts.api.urls import router as accounts_router
from accounts.api.urls import urlpatterns as accounts_url_patterns
from analytics.api.urls import urlpatterns as analytics_url_patterns
from billing.api.urls import urlpatterns as billing_url_patterns
from buyers.api.urls import router as buyers_router
from buyers.api.urls import urlpatterns as buyer_url_patterns
from caps.api.urls import router as caps_router
from caps.api.urls import urlpatterns as caps_url_patterns
from clients.api.urls import router as clients_router
from contracts.api.urls import router as contract_router
from contracts.api.urls import urlpatterns as contract_relation_url_patterns
from deliveries.api.urls import router as deliveries_router
from deliveries.api.urls import url_patterns as deliveries_url_patterns
from forms.api.urls import router as forms_router
from forms.api.urls import urlpatterns as forms_url_patterns
from geos.api.urls import urlpatterns as geos_url_patterns
from integrations.api.urls import router as integrations_router
from integrations.api.urls import url_patterns as integrations_url_patterns
from leads.api.urls import router as leads_router
from leads.api.urls import urlpatterns as leads_url_patterns
from organizations.api.urls import router as organizations_router
from partners.api.urls import router as partners_router
from partners.api.urls import urlpatterns as partner_url_patterns
from products.api.urls import router as products_router
from products.api.urls import urlpatterns as products_url_patterns
from search.api.urls import router as search_router
from search.api.urls import urlpatterns as search_url_patterns

router = routers.DefaultRouter()
router.registry.extend(accounts_router.registry)
router.registry.extend(buyers_router.registry)
router.registry.extend(caps_router.registry)
router.registry.extend(clients_router.registry)
router.registry.extend(contract_router.registry)
router.registry.extend(deliveries_router.registry)
router.registry.extend(forms_router.registry)
router.registry.extend(integrations_router.registry)
router.registry.extend(leads_router.registry)
router.registry.extend(organizations_router.registry)
router.registry.extend(partners_router.registry)
router.registry.extend(products_router.registry)
router.registry.extend(search_router.registry)

api_url_patterns = accounts_url_patterns + \
                   analytics_url_patterns + \
                   billing_url_patterns + \
                   buyer_url_patterns + \
                   caps_url_patterns + \
                   contract_relation_url_patterns + \
                   deliveries_url_patterns + \
                   forms_url_patterns + \
                   geos_url_patterns + \
                   integrations_url_patterns + \
                   leads_url_patterns + \
                   partner_url_patterns + \
                   products_url_patterns + \
                   router.urls + \
                   search_url_patterns

urlpatterns = [
                  path('admin/', admin.site.urls),
                  path('api/', include(api_url_patterns)),
                  path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
                  path('openapi', get_schema_view(title="Neutron API Docs", version="1.0.0"),
                       name='openapi-schema'),
                  path('swagger-ui/', TemplateView.as_view(
                      template_name='swagger-ui.html',
                      extra_context={'schema_url': 'openapi-schema'}
                  ), name='swagger-ui'),
                  path('search-docs/', TemplateView.as_view(
                      template_name='search-submit.html',
                      extra_context={'schema_url': 'openapi-schema'}
                  ))
              ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) + static(
    settings.STATIC_URL, document_root=settings.STATIC_ROOT)

if settings.ENV == settings.ENV_DEVELOPMENT:
    try:
        import debug_toolbar

        urlpatterns += [path('__debug__/', include(debug_toolbar.urls))]
        urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    except Exception:
        pass
