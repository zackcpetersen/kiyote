from rest_framework import routers

from products.api import viewsets as partner_views

router = routers.DefaultRouter()

router.register(r'products', partner_views.ProductViewSet)
