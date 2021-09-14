import datetime
from decimal import Decimal

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.models import Vertical
from forms.api.serializers import FormSerializer, HiddenFieldSerializer
from forms import constants
from forms.models import BaseOption, BaseOptionField, BaseTextField, \
    BaseBooleanField, BaseHiddenField, CreatedAtInjectedField, Field, Form, HiddenField, Option, \
    OptionField, TextField, BooleanField, AdditionalFormContent, AdditionalFormContentDoubleOptIn
from forms.api.serializers import CreatedAtInjectedFieldSerializer
from leads.models import Lead
from products.models.core_models import Brand, Product, ProductGroup


class CreateFieldsApiTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test', is_admin=True)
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
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)
        self.base_hidden_field = BaseHiddenField.objects.create(
            name='hidden field',
            label='hidden-field')

        # urls
        self.hidden_fields_url = '/api/hidden-fields/'

    def test_api_boolean_field_create(self):
        base_boolean_field_clone_response = self.c.post(
            '/api/boolean-fields/', {
                'label': self.base_boolean_field.label,
                'mapping': self.base_boolean_field.name,
                'form': self.buyer_contract.form.pk,
                'type': 'checkbox',
                'order': 0,
                'base_field': self.base_boolean_field.pk
            })
        boolean_field_create_response = self.c.put(
            '/api/boolean-fields/{}/'.format(base_boolean_field_clone_response.json()['id']), {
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
                'required': boolean_field.required
            })

    def test_api_option_field_create(self):
        base_option_field_clone_response = self.c.post('/api/option-fields/', {
            'label': self.base_option_field.label,
            'mapping': self.base_boolean_field.name,
            'type': 'select',
            'order': 0,
            'form': self.buyer_contract.form.pk,
            'base_field': self.base_option_field.pk})

        option_field_create_response = self.c.put(
            '/api/option-fields/{}/'.format(base_option_field_clone_response.json().get('id')), {
                'label': 'Option Test Field 1',
                'mapping': 'option-test-field-1',
                'delivery': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_option_field.pk
            }, content_type='application/json')
        option_field = OptionField.objects.get(mapping='option-test-field-1')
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

        option_field_get_response = self.c.get('/api/option-fields/{}/'.format(option_field.pk),
                                               content_type='application/json')

        self.assertEqual(
            option_field_get_response.json(),
            {
                'base_field': option_field.base_field.pk,
                'contract': option_field.contract,
                'deliver': option_field.deliver,
                'form': option_field.form.pk,
                'id': option_field.id,
                'inactive_options': option_field.inactive_options,
                'label': option_field.label,
                'mapping': option_field.mapping,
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
                'required': option_field.required
            }
        )

    def test_api_text_field_create(self):
        base_text_field_clone_response = self.c.post('/api/text-fields/', {
            'label': self.base_text_field.label,
            'mapping': self.base_text_field.name,
            'form': self.buyer_contract.form.pk,
            'type': 'text',
            'order': 0,
            'base_field': self.base_text_field.pk})

        text_field_label = 'Text Test Field 1'
        text_field_mapping = 'text-test-field-1'
        text_field_create_response = self.c.put(
            '/api/text-fields/{}/'.format(base_text_field_clone_response.json().get('id')), {
                'label': text_field_label,
                'mapping': text_field_mapping,
                'deliver': True,
                'form': self.buyer_contract.form.pk,
                'base_field': self.base_text_field.pk
            }, content_type='application/json')
        self.assertEqual(
            text_field_create_response.json(),
            {"id": base_text_field_clone_response.json().get('id'),
             "contract": self.buyer_contract.pk,
             "label": text_field_label,
             "mapping": text_field_mapping,
             "order": base_text_field_clone_response.json().get('order'),
             "type": "text",
             "deliver": True,
             "form": self.buyer_contract.form.pk,
             "base_field": self.base_text_field.pk,
             'required': base_text_field_clone_response.json().get('required')}
        )

    def test_api_hidden_field_create(self):
        mapping = 'hidden-field-1'
        form = self.buyer_contract.form.pk
        order = 2
        base_hidden_field_clone_response = self.c.post('/api/hidden-fields/', {
            'label': self.base_hidden_field.label,
            'mapping': mapping,
            'form': form,
            'order': order,
            'base_field': self.base_hidden_field.pk,
            'value': 'testing_val'})
        hidden_field_create_response = self.c.put(
            '/api/hidden-fields/{}/'.format(
                base_hidden_field_clone_response.json().get('id')), {
                'form': self.buyer_contract.form.pk,
                'mapping': mapping,
                'base_field': self.base_hidden_field.pk
            }, content_type='application/json')
        self.assertEqual(hidden_field_create_response.json().get('mapping'), mapping)

    def test_additional_form_content(self):
        test_form = Form.objects.create()
        base_double_opt_in_bool = BaseBooleanField.objects.create(
            name='double_opt_in', label='Double Opt In',
            type=constants.FIELD_TYPE_CHECKBOX)
        double_opt_in_bool = BooleanField.clone_base_field(
            form=test_form, order=0,
            base_field=base_double_opt_in_bool)

        AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...', boolean_field=double_opt_in_bool)

        AdditionalFormContent.objects.create(
            form=test_form, additional_content_block='By submitting...')

        form_response = self.c.get('/api/forms/{}/'.format(test_form.pk))

        expected = FormSerializer(test_form).data
        self.assertEqual(form_response.json(), expected)

    def test_base_field_attribute(self):
        test_form = Form.objects.create()
        base_hidden_field = BaseHiddenField.objects.create(
            name="base_hidden_field",
            label="blank"
        )
        base_field_id = base_hidden_field.id
        hidden_field0 = HiddenField.objects.create(
            form=test_form,
            mapping="base_hidden_field",
            deliver=False,
            required=False,
            order=0,
            base_field=base_hidden_field
        )
        hidden_field1 = HiddenField.objects.create(
            form=test_form,
            mapping="base_hidden_field",
            deliver=False,
            required=False,
            order=0
        )

        hidden_field0_serializer = HiddenFieldSerializer(hidden_field0).data
        hidden_field1_serializer = HiddenFieldSerializer(hidden_field1).data

        hidden_field0_data = {
            "id": 1,
            "mapping": "base_hidden_field",
            "deliver": "false",
            "required": "false",
            "form": test_form.id,
            "base_field": base_field_id
        }

        hidden_field1_data = {
            "mapping": "base_hidden_field",
            "deliver": "false",
            "required": "false",
            "form": test_form.id
        }

        hidden_field0_post_response = self.c.put('{}{}/'.format(self.hidden_fields_url, hidden_field0.id),
                                                  data=hidden_field0_data, content_type="application/json")
        hidden_field1_post_response = self.c.put('{}{}/'.format(self.hidden_fields_url, hidden_field1.id),
                                                  data=hidden_field1_data, content_type="application/json")

        self.assertEqual(hidden_field0_post_response.json(), hidden_field0_serializer)
        self.assertEqual(hidden_field1_post_response.json(), hidden_field1_serializer)


class CreateInjectedFieldApiTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
        self.testing_date_format = '%Y-%m-%d'

    def test_created_at_injected_field_serializer_validation(self):
        injected_field = CreatedAtInjectedField.objects.create(
            form=self.buyer_contract.form,
            key='created_at',
            format='yyyy-mm-dd')

        serializer = CreatedAtInjectedFieldSerializer(data=injected_field)
        self.assertFalse(serializer.is_valid())

    def test_form_generate_injected_fields(self):
        key = 'created_at'
        CreatedAtInjectedField.objects.create(
            form=self.buyer_contract.form,
            key=key,
            format=self.testing_date_format)
        lead = Lead.objects.create()

        today = datetime.datetime.now().strftime(self.testing_date_format)
        expected = {key: today}
        actual = self.buyer_contract.form.generate_injected_fields(lead)

        self.assertEqual(expected, actual)


class DuplicateFieldExceptionTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test', is_admin=True)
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
                                             password='test',
                                             is_admin=True)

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
            ordered_fields = sorted(list(form['fields']), key=lambda x: x)
            form = Field.objects.get(id=ordered_fields[-1])
            attr = getattr(form, 'label')
            self.assertEqual(attr, label)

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
