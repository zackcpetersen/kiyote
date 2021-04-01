from rest_framework import viewsets, views
from rest_framework.response import Response
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from accounts.api.serializers import UserSerializer
from accounts.email_controller import EmailController
from accounts import forms as account_forms
from accounts.models import User


class UserViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = User.objects.all()
    serializer_class = UserSerializer


class CurrentUserView(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(status=200, data=serializer.data)


class UserResetPasswordView(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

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
