from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.exceptions import BuyerContractDuplicateFieldException
from buyers.models import BuyerContract
from clients.models import Client
from datetime import datetime
from forms import constants
from forms.models import Form, BaseOption, BaseOptionField, BaseTextField, Option, OptionField

import json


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
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(client=self.client, name='buyer contract 1')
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
            'form': self.buyer_contract.form.pk,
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


class DuplicateFieldExceptionTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test', last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(client=self.client, name='buyer contract 1')
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)
        self.base_option_field = BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)

    def test_duplicate_option_field_exception(self):
        option_field_create_response = self.c.post('/api/option-field/', {
            'label': 'Option Test Field 1',
            'mapping': 'option-test-field-1',
            'deliver': True,
            'form': self.buyer_contract.form.pk,
            'base_field': self.base_option_field.pk})

        with self.assertRaises(BuyerContractDuplicateFieldException):
            option_field_create_response = self.c.post('/api/option-field/', {
                'label': 'Option Test Field 1',
                'mapping': 'option-test-field-1',
                'deliver': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_option_field.pk})

    def test_duplicate_text_field_exception(self):
        text_field_create_response = self.c.post('/api/text-field/', {
            'label': 'Text Test Field 1',
            'mapping': 'text-test-field-1',
            'deliver': True,
            'form': self.buyer_contract.form.pk,
            'base_field': self.base_text_field.pk})

        with self.assertRaises(BuyerContractDuplicateFieldException):
            text_field_create_response = self.c.post('/api/text-field/', {
                'label': 'Text Test Field 1',
                'mapping': 'text-test-field-1',
                'deliver': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_text_field.pk})


class CreateOptionFieldApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test', last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(client=self.client, name='buyer contract 1')
        self.base_option_field = BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)
        self.base_option1 = BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 1",
            value="base-option-1",
            order=0)
        self.base_option2 = BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 2",
            value="base-option-2",
            order=1)

    def test_api_option_field_create(self):
        option_field_create = self.c.post('/api/option-field/', {
            'label': 'Option Test Field 1',
            'mapping': 'option-test-field-1',
            'deliver': True,
            'form': self.buyer_contract.form.pk,
            'base_field': self.base_option_field.pk})
        option_field = OptionField.objects.first()
        option1 = Option.objects.create(
            field=option_field, base_option=self.base_option1, order=0,
            label='Option 1', mapping='option1', scrub=False, hide=False)
        option2 = Option.objects.create(
            field=option_field, base_option=self.base_option2, order=1,
            label='Option 2', mapping='option2', scrub=False, hide=False)
        self.maxDiff = None
        option_field_get_response = self.c.get('/api/option-field/')
        self.assertEqual(
            json.loads(json.dumps(option_field_get_response.json())),
            [{"id": 1,
             "options": [
                 {"id": 1,
                  "order": 0,
                  "label": "Option 1",
                  "mapping": "option1",
                  "scrub": False,
                  "hide": False,
                  "field": 1,
                  "base_option": 1},
                 {"id": 2,
                  "order": 1,
                  "label": "Option 2",
                  "mapping": "option2",
                  "scrub": False,
                  "hide": False,
                  "field": 1,
                  "base_option": 2}
             ],
             "label": "Option Test Field 1",
             "mapping": "option-test-field-1",
             "deliver": True,
             "form": 1,
             "base_field": 1}]
        )
