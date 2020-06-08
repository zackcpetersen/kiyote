from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.exceptions import BuyerContractDuplicateFieldException
from buyers.models import BuyerContract
from clients.models import Client
from forms import constants
from forms.models import BaseOption, BaseOptionField, BaseTextField, Option, \
    OptionField, TextField

import json


class CreateFormApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')

    def test_api_form_create(self):
        form_create_response = self.c.post('/api/forms/', {})
        self.assertEqual(
            form_create_response.json(),
            {
                "fields": [],
                "id": 1
            }
        )


class CreateTextFieldApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1')
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)

    def test_api_text_field_create(self):
        base_text_field_clone_response = self.c.post('/api/text-fields/', {
            'label': self.base_text_field.label,
            'mapping': '',
            'form': self.buyer_contract.form.pk,
            'type': 'text',
            'order': 0,
            'base_field': self.base_text_field.pk})
        text_field_create_response = self.c.put(
            '/api/text-fields/1/', {
                'label': 'Text Test Field 1',
                'mapping': 'text-test-field-1',
                'deliver': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_text_field.pk
            }, content_type='application/json')
        self.assertEqual(
            text_field_create_response.json(),
            {"id": 1,
             "label": "Text Test Field 1",
             "mapping": "text-test-field-1",
             "order": 0,
             "type": "text",
             "deliver": True,
             "form": 1,
             "base_field": 1}
        )


class DuplicateFieldExceptionTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1')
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
        OptionField.objects.create(label='Option Test Field 1',
                                   mapping='option-test-field-1',
                                   deliver=True,
                                   form=self.buyer_contract.form,
                                   base_field=self.base_option_field)

        with self.assertRaises(BuyerContractDuplicateFieldException):
            OptionField.objects.create(label='Option Test Field 1',
                                       mapping='option-test-field-1',
                                       deliver=True,
                                       form=self.buyer_contract.form,
                                       base_field=self.base_option_field)

    def test_duplicate_text_field_exception(self):
        TextField.objects.create(label='Text Test Field 1',
                                 mapping='text-test-field-1',
                                 deliver=True,
                                 form=self.buyer_contract.form,
                                 base_field=self.base_text_field)

        with self.assertRaises(BuyerContractDuplicateFieldException):
            TextField.objects.create(label='Text Test Field 1',
                                     mapping='text-test-field-1',
                                     deliver=True,
                                     form=self.buyer_contract.form,
                                     base_field=self.base_text_field)


class CreateOptionFieldApiTest(TenantTestCase):

    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1')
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
        base_option_field_clone_response = self.c.post('/api/option-fields/', {
            'label': self.base_option_field.label,
            'mapping': '',
            'type': 'select',
            'order': 0,
            'form': self.buyer_contract.form.pk,
            'base_field': self.base_option_field.pk})

        self.assertEqual(
            base_option_field_clone_response.json(),
            {
                'id': 1,
                'options': [
                    {
                        'id': 2,
                        'order': 0,
                        'label': 'Base Option 1',
                        'mapping': 'base-option-1',
                        'scrub': False,
                        'hide': False,
                        'field': 1,
                        'base_option': 1
                    },
                    {
                        'id': 1,
                        'order': 1,
                        'label': 'Base Option 2',
                        'mapping': 'base-option-2',
                        'scrub': False,
                        'hide': False,
                        'field': 1,
                        'base_option': 2
                    }
                ],
                'label': 'Option Field 1',
                'mapping': None,
                'order': 0,
                'deliver': True,
                'type': 'select',
                'form': 1,
                'base_field': 1
            }
        )

        option_field_create_response = self.c.put(
            '/api/option-fields/1/', {
                'label': 'Option Test Field 1',
                'mapping': 'option-test-field-1',
                'delivery': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_option_field.pk
            }, content_type='application/json')
        option_field = OptionField.objects.get(label='Option Test Field 1')
        option1 = self.c.put('/api/options/1/', {
            'field': option_field.pk,
            'base_option': self.base_option1.pk,
            'order': 0,
            'label': 'Option 1',
            'mapping': 'option1',
            'scrub': False,
            'hide': False
        }, content_type='application/json')

        option2 = self.c.put('/api/options/2/', {
            'field': option_field.pk,
            'base_option': self.base_option2.pk,
            'order': 1,
            'label': 'Option 2',
            'mapping': 'option2',
            'scrub': False,
            'hide': False
        }, content_type='application/json')

        self.maxDiff = None
        option_field_get_response = self.c.get('/api/option-fields/', {},
                                               content_type='application/json')

        self.assertEqual(
            option_field_get_response.json(),
            [{
                'base_field': 1,
                'deliver': True,
                'form': 1,
                'id': 1,
                'label': 'Option Test Field 1',
                'mapping': 'option-test-field-1',
                'options': [
                    {'base_option': 1, 'field': 1, 'hide': False, 'id': 1,
                     'label': 'Option 1', 'mapping': 'option1', 'order': 0,
                     'scrub': False},
                    {'base_option': 2, 'field': 1, 'hide': False, 'id': 2,
                     'label': 'Option 2', 'mapping': 'option2', 'order': 1,
                     'scrub': False},
                ],
                'order': 0,
                'type': 'select',
            }]
        )
