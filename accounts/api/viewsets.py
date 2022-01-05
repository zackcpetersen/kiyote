from django.db.models import Q

from rest_framework import viewsets, views
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.api.serializers import UserSerializer, UserAvatarSerializer, UserChangeLogSerializer
from accounts.permissions import IsAdmin, IsOwnerOrAdminElseReadOnly
from neutron.controllers.email_controller import EmailController
from accounts import forms as account_forms
from accounts.models import User, UserAvatar, UserChangeLog


class UserViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    permission_classes = [IsAdmin]

    queryset = User.objects.all()
    serializer_class = UserSerializer


class CurrentUserView(views.APIView):
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(status=200, data=serializer.data)


class UserResetPasswordView(views.APIView):
    def post(self, request):
        form = account_forms.UserResetPasswordForm(request.data)
        if form.is_valid():
            request.user.set_password(form.cleaned_data['password'])
            request.user.pass_valid = True
            request.user.save()
            data = {'password': 'Password Successfully Changed'}
            return Response(status=200, data=data)
        return Response(status=400, data=form.errors)


class UserForgotPasswordView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        form = account_forms.ForgotPasswordForm(request.data)
        if form.is_valid():
            user = form.cleaned_data['user']
            email_subj = EmailController.create_forgot_pass_subject(user.email)
            User.objects.email_rand_pass(user, email_subj)
            data = {
                'password': 'A temporary password has been sent to {}'.format(form.cleaned_data['email'])
            }
            return Response(status=200, data=data)
        return Response(status=400, data=form.errors)


class UserAvatarViewset(viewsets.ModelViewSet):
    permission_classes = [IsOwnerOrAdminElseReadOnly]

    queryset = UserAvatar.objects.all()
    serializer_class = UserAvatarSerializer


class UserChangeLogView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request, **kwargs):
        form = account_forms.UserChangeLogForm(request.GET)
        if form.is_valid():
            cleaned_data = form.cleaned_data
            user_query = Q(user=cleaned_data['user']) if cleaned_data['user'] else Q()
            model_name_query = Q(model_name=cleaned_data['model_name']) if cleaned_data['model_name'] else Q()
            instance_id_query = Q(instance_id=cleaned_data['instance_id']) if cleaned_data['instance_id'] else Q()
            action_query = Q(action=cleaned_data['action']) if cleaned_data['action'] else Q()
            query_data = UserChangeLog.objects.filter(user_query, model_name_query, instance_id_query, action_query, created_at__range=(cleaned_data['start_date'], cleaned_data['end_date']))
            serializer = UserChangeLogSerializer(query_data, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
