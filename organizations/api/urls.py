from rest_framework import routers

from organizations.api import viewsets as organization_views

router = routers.DefaultRouter()

router.register(r'organizations', organization_views.OrganizationViewSet)
router.register(r'portals', organization_views.PortalViewSet)

