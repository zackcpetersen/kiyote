from decimal import Decimal

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.models import Vertical
from forms import constants
from forms.models import BaseOption, BaseOptionField, BaseTextField, \
    BaseBooleanField, Option, OptionField, TextField, BooleanField, \
    InjectedFieldType, InjectedField, AdditionalFormContentTcpa
from neutron import constants as neutron_constants
from products.models.core_models import Brand, Product, ProductGroup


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
                "buyer_contract": None,
                "offer_contract": None,
                "fields": [],
                "injected_fields": [],
                "additional_form_content_tcpa": [],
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
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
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
             "contract": self.buyer_contract.pk,
             "label": "Text Test Field 1",
             "mapping": "text-test-field-1",
             "order": 0,
             "type": "text",
             "deliver": True,
             "form": self.buyer_contract.form.pk,
             "base_field": self.base_text_field.pk,
             'value': None}
        )


class CreateBooleanFieldApiTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
        self.base_boolean_field = BaseBooleanField.objects.create(
            name='base-boolean-field-1',
            label='Base Boolean Field 1',
            description='This is a base boolean field.',
            type=constants.FIELD_TYPE_CHECKBOX)

    def test_api_boolean_field_create(self):
        base_boolean_field_clone_response = self.c.post(
            '/api/boolean-fields/', {
                'label': self.base_boolean_field.label,
                'mapping': '',
                'form': self.buyer_contract.form.pk,
                'type': 'checkbox',
                'order': 0,
                'base_field': self.base_boolean_field.pk
            })
        boolean_field_create_response = self.c.put(
            '/api/boolean-fields/1/', {
                'label': 'Test Boolean Field 1',
                'mapping': 'test-boolean-field-1',
                'deliver': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_boolean_field.pk
            }, content_type='application/json')

        boolean_field = BooleanField.objects.last()
        self.assertEqual(
            boolean_field_create_response.json(),
            {
                "id": boolean_field.id,
                "contract": boolean_field.contract,
                "label": boolean_field.label,
                "mapping": boolean_field.mapping,
                "order": boolean_field.order,
                "type": boolean_field.type,
                "deliver": boolean_field.deliver,
                "form": boolean_field.form.pk,
                "base_field": boolean_field.base_field.pk,
                'value': None
            })


class CreateInjectedFieldApiTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)

    def test_api_injected_field_type_create(self):
        injected_field_type_create_response = self.c.post(
            '/api/injected-field-types/',
            {'field_type': 'testing'})
        injected_field_type = InjectedFieldType.objects.get(
            field_type='testing')
        self.assertEqual(
            injected_field_type_create_response.json(),
            {"id": injected_field_type.pk,
             "field_type": injected_field_type.field_type}
        )

    def test_api_injected_field_create(self):
        injected_field_type = InjectedFieldType.objects.create(
            field_type='hidden')
        injected_field_create_response = self.c.post(
            '/api/injected-fields/', {
                'form': self.buyer_contract.form.pk,
                'field_type': injected_field_type.pk,
                'field_key': 'testing',
                'field_value': '',
                'posting_params': 'testing[param]'
            }, content_type='application/json')
        injected_field = InjectedField.objects.get(field_key='testing')
        self.assertEqual(
            injected_field_create_response.json(),
            {"id": 1,
             "field_type": injected_field.field_type.pk,
             "field_key": injected_field.field_key,
             "field_value": injected_field.field_value,
             "posting_params": injected_field.posting_params,
             "form": self.buyer_contract.form.pk}
        )


class CreateAdditionalFormContentTcpaTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
        self.injected_field_type = InjectedFieldType.objects.create(
            field_type='hidden')
        self.leadid_toggle_field = InjectedField.objects.create(
            form=self.buyer_contract.form, field_type=self.injected_field_type,
            field_key='leadid_toggle', field_value='', posting_params='')
        self.base_boolean_field = BaseBooleanField.objects.create(
            name='double_optin', label='Base Double Opt-In',
            description='testing', type=constants.FIELD_TYPE_CHECKBOX)
        self.double_optin_field = BooleanField.objects.create(
            form=self.buyer_contract.form,
            label=self.base_boolean_field.label,
            type=self.base_boolean_field.type,
            base_field=self.base_boolean_field)
        self.double_optin_field.label = 'TCPA Double Opt-In'
        self.double_optin_field.mapping = 'tcpa-double-optin'
        self.double_optin_field.deliver = True
        self.double_optin_field.save()

    def test_create_additional_form_content_tcpa(self):
        additional_form_content_create_response = self.c.post(
            '/api/additional-form-content/', {
                'form': self.buyer_contract.form.pk,
                'additional_content_type': 'tcpa',
                'additional_content_block': 'This is a test of TCPA content.',
                'leadid_toggle': True,
                'leadid_toggle_field': self.leadid_toggle_field.pk,
                'double_optin': True,
                'double_optin_field': self.double_optin_field.pk
            }, content_type='application/json')
        additional_form_content_tcpa = AdditionalFormContentTcpa.objects.last()
        self.assertEqual(
            additional_form_content_create_response.json(),
            {"id": additional_form_content_tcpa.id,
             "leadid_toggle": additional_form_content_tcpa.leadid_toggle,
             "leadid_toggle_field": additional_form_content_tcpa.leadid_toggle_field.pk,
             "double_optin": additional_form_content_tcpa.double_optin,
             "double_optin_field": additional_form_content_tcpa.double_optin_field.pk,
             "additional_content_type": additional_form_content_tcpa.additional_content_type,
             "additional_content_block": additional_form_content_tcpa.additional_content_block,
             "form": additional_form_content_tcpa.form.pk}
        )


class DuplicateFieldExceptionTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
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

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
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

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            TextField.objects.create(label='Text Test Field 1',
                                     mapping='text-test-field-1',
                                     deliver=True,
                                     form=self.buyer_contract.form,
                                     base_field=self.base_text_field)


class CreateOptionFieldApiTest(TenantTestCase):

    def setUp(self):
        self.maxDiff = None

        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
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

        option_field_create_response = self.c.put(
            '/api/option-fields/1/', {
                'label': 'Option Test Field 1',
                'mapping': 'option-test-field-1',
                'delivery': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_option_field.pk
            }, content_type='application/json')
        option_field = OptionField.objects.get(label='Option Test Field 1')
        self.c.put('/api/options/{}/'.format(option_field.options.get(label='Base Option 1').pk), {
            'field': option_field.pk,
            'label': 'Option 1',
            'mapping': 'option1'
        }, content_type='application/json')

        self.c.put('/api/options/{}/'.format(option_field.options.get(label='Base Option 2').pk), {
            'field': option_field.pk,
            'label': 'Option 2',
            'mapping': 'option2'
        }, content_type='application/json')

        option1 = Option.objects.get(label='Option 1')
        option2 = Option.objects.get(label='Option 2')

        option_field_get_response = self.c.get('/api/option-fields/', {},
                                               content_type='application/json')

        self.assertEqual(
            option_field_get_response.json(),
            [{
                'base_field': option_field.base_field.pk,
                'contract': option_field.contract,
                'deliver': option_field.deliver,
                'form': option_field.form.pk,
                'id': option_field.id,
                'inactive_options': option_field.inactive_options,
                'label': option_field.label,
                'mapping': option_field.mapping,
                'value': None,
                'options': [
                    {
                        'base_option': {
                            'field': option1.base_option.field.id,
                            'id': option1.base_option.id,
                            'label': option1.base_option.label,
                            'order': option1.base_option.order,
                            'value': option1.base_option.value
                        },
                        'field': option1.field.pk,
                        'hide': option1.hide,
                        'id': option1.pk,
                        'label': option1.label,
                        'mapping': option1.mapping,
                        'order': option1.order,
                        'scrub': option1.scrub
                    },
                    {
                        'base_option': {
                            'field': option2.base_option.field.id,
                            'id': option2.base_option.id,
                            'label': option2.base_option.label,
                            'order': option2.base_option.order,
                            'value': option2.base_option.value
                        },
                        'field': option2.field.pk,
                        'hide': option2.hide,
                        'id': option2.pk,
                        'label': option2.label,
                        'mapping': option2.mapping,
                        'order': option2.order,
                        'scrub': option2.scrub
                    },
                ],
                'order': option_field.order,
                'type': option_field.type,
            }]
        )


class AddDeleteFormFieldsBulkTest(TenantTestCase):
    def setUp(self):
        # Create Clients
        self.client = Client.objects.create(
            name='Regular Client', slug='regular')

        # Create BuyerContracts
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client,
            name='Online Fitness',
            rpl=Decimal(10.0),
            vertical=self.vertical
        )
        self.buyer_contract_secondary = BuyerContract.objects.create(
            client=self.client,
            name='Home Workouts',
            vertical=self.vertical
        )
        self.brand = Brand.objects.create(name='test brand')
        self.prod_group = ProductGroup.objects.create(
            name='test prod group', brand=self.brand)
        self.product = Product.objects.create(name='test product', product_group=self.prod_group)
        offer_data = {'product_id': self.product.pk}
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Test offercontract',
            parent=self.buyer_contract,
            offer_data=offer_data)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.buyer_url = '/api/buyers/'
        self.create_text_fields_url = '/api/create-text-fields/buyers/'
        self.create_option_fields_url = '/api/create-option-fields/buyers/'
        self.delete_fields_url = '/api/delete-fields/buyers/'

    def test_buyer_contract_form_field_add_delete(self):
        # Assert no form fields exist
        buyer_contract_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract.pk))
        self.assertFalse(buyer_contract_response.json()['form']['fields'])

        # Create base form fields
        self.base_text_first_name = BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT,
            name='First Name',
            label='first_name',
        )
        self.base_text_phone = BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT,
            name='Phone Number',
            label='phone',
        )
        self.base_option_state = BaseOptionField.objects.create(
            type=constants.FIELD_TYPE_SELECT,
            name='State',
            label='state',
        )
        self.base_option_gender = BaseOptionField.objects.create(
            type=constants.FIELD_TYPE_SELECT,
            name='Gender',
            label='gender',
        )

        # Create form fields
        label = 'First_name'
        order = 1
        text_field_data = {
            'contract_forms': [self.buyer_contract.form.pk, self.buyer_contract_secondary.form.pk],
            'base_field': self.base_text_first_name.pk,
            'type': constants.FIELD_TYPE_TEXT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': True
        }
        self.create_form_fields(self.create_text_fields_url, label, text_field_data)

        label = 'Phone'
        order += 1
        text_field_data = {
            'contract_forms': [self.buyer_contract.form.pk, self.buyer_contract_secondary.form.pk],
            'base_field': self.base_text_phone.pk,
            'type': constants.FIELD_TYPE_TEXT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': True
        }
        self.create_form_fields(self.create_text_fields_url, label, text_field_data)

        label = 'State'
        order += 1
        option_field_data = {
            'contract_forms': [self.buyer_contract.form.pk, self.buyer_contract_secondary.form.pk],
            'base_field': self.base_option_state.pk,
            'type': constants.FIELD_TYPE_SELECT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': False
        }
        self.create_form_fields(self.create_option_fields_url, label, option_field_data)

        label = 'Gender'
        order += 1
        option_field_data = {
            'contract_forms': [self.buyer_contract.form.pk, self.buyer_contract_secondary.form.pk],
            'base_field': self.base_option_gender.pk,
            'type': constants.FIELD_TYPE_SELECT,
            'label': label,
            'mapping': 'gender',
            'order': order,
            'deliver': False
        }
        self.create_form_fields(self.create_option_fields_url, label, option_field_data)

        # Delete form fields
        delete_data = {
            'form': self.buyer_contract.form.pk,
            'fields': [field.pk for field in self.buyer_contract.form.fields.all()]
        }
        delete_response = self.c.post(self.delete_fields_url, data=delete_data)
        self.assertFalse(delete_response.json()['fields'])

        delete_data = {
            'form': self.buyer_contract_secondary.form.pk,
            'fields': [field.pk for field in self.buyer_contract_secondary.form.fields.all()]
        }
        delete_response = self.c.post(self.delete_fields_url, data=delete_data)
        self.assertFalse(delete_response.json()['fields'])

    def create_form_fields(self, url, label, data):
        response = self.c.post(url, data=data)
        for form in response.json():
            ordered_fields = sorted(form['fields'], key=lambda x: x['id'])
            self.assertEqual(ordered_fields[-1]['label'], label)

    def test_used_base_fields(self):
        used_base_field_endpoint = '/api/used-base-fields/'

        form = self.buyer_contract.form
        base_text_field_first = BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT, name='first', label='First')
        base_text_field_last = BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT, name='last', label='Last')

        TextField.objects.create(form=form, base_field=base_text_field_first)
        TextField.objects.create(form=form, base_field=base_text_field_last)

        offercontract_form_pk = self.offer_contract.form.pk

        response = self.c.get(used_base_field_endpoint, {'form': offercontract_form_pk})
        expected_offercontract_data = {'parent': self.offer_contract.parent.pk,
                                       'id': self.offer_contract.pk,
                                       'name': self.offer_contract.name}
        expected_used_fields = [base_text_field_first.pk, base_text_field_last.pk]

        self.assertEqual(response.json()[0].get('offer_contract'), expected_offercontract_data)
        self.assertEqual(sorted(response.json()[1].get('used_fields')),
                         sorted(expected_used_fields))
