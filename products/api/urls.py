from django.urls import path
from rest_framework import routers

from products.api import viewsets as product_views

router = routers.DefaultRouter()

router.register(r'brands', product_views.BrandViewSet)
router.register(r'brand-logos', product_views.BrandLogoViewSet)
router.register(r'brand-banners', product_views.BrandBannerViewSet)
router.register(r'campuses', product_views.CampusViewSet)
router.register(r'products', product_views.ProductViewSet)
router.register(r'product-groups', product_views.ProductGroupViewSet)
router.register(r'product-group-logos', product_views.ProductGroupLogoViewSet)
router.register(r'product-group-banners', product_views.ProductGroupBannerViewSet)
router.register(r'education-products', product_views.EducationProductViewSet)
router.register(r'employment-products', product_views.EmploymentProductViewSet)
router.register(r'employment-locations', product_views.EmploymentLocationViewSet)

urlpatterns = [
    path('degree-levels/', product_views.DegreeLevelView.as_view()),
    path('areas-of-interest/', product_views.AreaOfInterestView.as_view()),
    path('education-levels/', product_views.EducationLevelView.as_view()),
    path('genders/', product_views.GenderView.as_view()),
    path('how-likely-to-enroll/', product_views.HowLikelyToEnrollView.as_view()),
    path('high-school-grad-years/', product_views.HighSchoolGradYearView.as_view()),
    path('learning-location-preferences/', product_views.LearningLocationPreferenceView.as_view()),
    path('start-dates/', product_views.StartDateView.as_view()),
    path('work-types/', product_views.WorkTypeView.as_view()),
    path('product_brand_image_bulk/', product_views.BannerProductGroupImageBulkDeleteView.as_view()),
]
