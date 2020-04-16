from rest_framework import routers

from products.api import viewsets as product_views

router = routers.DefaultRouter()

router.register(r'brands', product_views.BrandViewSet)
router.register(r'products', product_views.ProductViewSet)
router.register(r'campus', product_views.CampusViewSet)
router.register(r'education-products', product_views.EducationProductViewSet)
