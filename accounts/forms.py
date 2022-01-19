import datetime
import pytz

from django.apps import apps
from django.forms import CharField, EmailField, Form, IntegerField, DateTimeField, ChoiceField, ModelChoiceField

from accounts.constants import ACTION_CHOICES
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


class UserChangeLogForm(Form):
    model_name = ChoiceField(choices=[(model.__name__, model.__name__) for model in apps.get_models()], required=False)
    instance_id = IntegerField(required=False)
    action = ChoiceField(choices=ACTION_CHOICES, required=False)
    user = ModelChoiceField(queryset=User.objects.all(), required=False)
    start_date = DateTimeField(required=False)
    end_date = DateTimeField(required=False)

    def clean(self):
        today = datetime.datetime.now(tz=pytz.UTC)
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today - datetime.timedelta(days=7)
        if not self.data.get('end_date'):
            self.cleaned_data['end_date'] = today + datetime.timedelta(days=1)

        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

    def clean_end_date(self):
        if self.cleaned_data.get('end_date'):
            return self.cleaned_data['end_date'] + datetime.timedelta(days=1)
