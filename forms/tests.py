import json

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from datetime import datetime
from accounts.models import User
from django.test import Client, TransactionTestCase
from forms import constants
from forms.models import Form, BaseOption, BaseOptionField, BaseTextField


class CreateFormApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test', last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')

    def test_api_form_create(self):
        form_create_response = self.c.post('/api/forms/', {})
        self.assertEqual(
            json.loads(json.dumps(form_create_response.json())),
            {
                "fields": []
            }
        )


class CreateTextFieldApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test', last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.form = Form.objects.create()
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)

    def test_api_text_field_create(self):
        text_field_create_response = self.c.post('/api/text-field/', {
            'label': 'Text Test Field 1',
            'mapping': 'text-test-field-1',
            'deliver': True,
            'form': self.form.pk,
            'base_field': self.base_text_field.pk})
        self.assertEqual(
            json.loads(json.dumps(text_field_create_response.json())),
            {"id": 1,
             "label": "Text Test Field 1",
             "mapping": "text-test-field-1",
             "deliver": True,
             "form": 1,
             "base_field": 1}
        )


class CreateOptionFieldApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test', last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.form = Form.objects.create()
        self.base_option_field = BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)
        self.base_option1 = BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 1",
            value="base-option-1",
            order=1,
            created_at=datetime.now(),
            updated_at=datetime.now())
        self.base_option2 = BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 2",
            value="base-option-2",
            order=2,
            created_at=datetime.now(),
            updated_at=datetime.now())
        self.base_option3 = BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 3",
            value="base-option-3",
            order=3,
            created_at=datetime.now(),
            updated_at=datetime.now())

    def test_api_option_field_create(self):
        option_field_create_response = self.c.post('/api/option-field/', {
            'label': 'Option Test Field 1',
            'mapping': 'option-test-field-1',
            'deliver': True,
            'form': self.form.pk,
            'base_field': self.base_option_field.pk})
        self.assertEqual(
            json.loads(json.dumps(option_field_create_response.json())),
            {"id": 1,
             "options": [],
             "label": "Option Test Field 1",
             "mapping": "option-test-field-1",
             "deliver": True,
             "form": 1,
             "base_field": 1}
        )
