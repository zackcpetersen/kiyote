from rest_framework import routers

from clients.api import viewsets as clients_views

router = routers.DefaultRouter()

router.register(r'clients', clients_views.ClientViewSet)
