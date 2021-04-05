from django.forms import CharField, EmailField, Form

from accounts.models import User


class UserResetPasswordForm(Form):
    new_password = CharField(max_length=99)
    confirm_password = CharField(max_length=99)

    def clean(self):
        if self.cleaned_data['new_password'] != self.cleaned_data['confirm_password']:
            msg = 'Both passwords must match!'
            self.add_error('confirm_password', msg)
        else:
            self.cleaned_data['password'] = self.cleaned_data['new_password']


class ForgotPasswordForm(Form):
    email = EmailField()

    def clean_email(self):
        user = User.objects.filter(email=self.cleaned_data['email']).first()
        if user:
            self.cleaned_data['user'] = user
            return self.cleaned_data['email']

        msg = '{} is not associated to an account!'.format(self.cleaned_data['email'])
        self.add_error('email', msg)
