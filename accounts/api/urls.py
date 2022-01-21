from django.urls import path, include
from rest_framework import routers

from accounts.api import viewsets as account_views

router = routers.DefaultRouter()

urlpatterns = [
    path('accounts/', include('rest_auth.urls')),
    path('current-user/', account_views.CurrentUserView.as_view()),
    path('reset-password/', account_views.UserResetPasswordView.as_view()),
    path('forgot-password/', account_views.UserForgotPasswordView.as_view()),
    path('user-change-log/', account_views.UserChangeLogView.as_view())
]

router.register(r'users', account_views.UserViewSet)
router.register(r'user-avatars', account_views.UserAvatarViewset)
