from rest_framework import routers

from caps.api import viewsets as caps_views

router = routers.DefaultRouter()

router.register(r'caps', caps_views.CapsViewSet)
router.register(r'day-cap', caps_views.DayCapViewSet)
router.register(r'month-cap', caps_views.MonthCapViewSet)
