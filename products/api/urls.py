from rest_framework import routers

from products.api import viewsets as product_views

router = routers.DefaultRouter()

router.register(r'brands', product_views.BrandViewSet)
router.register(r'products', product_views.ProductViewSet)
router.register(r'verticals', product_views.VerticalViewSet)
router.register(r'vertical-attributes', product_views.VerticalAttributeViewSet)
router.register(r'vertical-attribute-contents',
                product_views.VerticalAttributeContentViewSet)
