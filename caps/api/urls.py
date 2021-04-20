from django.urls import path
from rest_framework import routers

from caps.api import viewsets as caps_views

router = routers.DefaultRouter()

urlpatterns = [
    path('day-cap-bulk/', caps_views.DayCapBulkUpdateView.as_view())
]

router.register(r'caps', caps_views.CapsViewSet)
router.register(r'day-cap', caps_views.DayCapViewSet)
router.register(r'month-cap', caps_views.MonthCapViewSet)
