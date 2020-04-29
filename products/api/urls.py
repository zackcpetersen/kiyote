from rest_framework import routers

from products.api import viewsets as product_views

router = routers.DefaultRouter()

router.register(r'addresses', product_views.AddressViewSet)
router.register(r'brands', product_views.BrandViewSet)
router.register(r'brand-logos', product_views.BrandLogoViewSet)
router.register(r'brand-banners', product_views.BrandBannerViewSet)
router.register(r'product-groups', product_views.ProductGroupViewSet)
router.register(r'products', product_views.ProductViewSet)
router.register(r'campuses', product_views.CampusViewSet)
router.register(r'campus-logos', product_views.CampusLogoViewSet)
router.register(r'campus-banners', product_views.CampusBannerViewSet)
router.register(r'education-products', product_views.EducationProductViewSet)
