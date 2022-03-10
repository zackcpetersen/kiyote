import datetime
from decimal import Decimal
from tempfile import TemporaryFile

from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.models import Vertical
from forms.api.serializers import BooleanFieldSerializer, FormSerializer, HiddenFieldSerializer
from forms import constants
from forms import exceptions as form_exceptions
from forms import models as form_models
from forms.api.serializers import CreatedAtInjectedFieldSerializer
from integrations.models import ApiIntegrationContract
from leads.models import Lead
from partners.models import PartnerContract
from products.models.core_models import Brand, Product, ProductGroup


class CreateFieldsApiTest(FastTenantTestCase):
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
        self.base_boolean_field = form_models.BaseBooleanField.objects.create(
            name='base-boolean-field-1',
            label='Base Boolean Field 1',
            description='This is a base boolean field.',
            type=constants.FIELD_TYPE_CHECKBOX)

        self.base_option_field = form_models.BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)
        self.base_option1 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 1",
            value="base-option-1",
            order=0)
        self.base_option2 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 2",
            value="base-option-2",
            order=1)
        self.base_option_field_secondary = form_models.BaseOptionField.objects.create(
            name='option-field-2',
            label='Option Field 2',
            description='Option Field 2',
            type=constants.FIELD_TYPE_SELECT
        )
        self.base_text_field = form_models.BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)
        self.base_hidden_field = form_models.BaseHiddenField.objects.create(
            name='hidden field',
            label='hidden-field')

        # Misc
        self.bulk_option_create_from_csv_url = '/api/bulk-option-create/'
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

        boolean_field = form_models.BooleanField.objects.last()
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
                'required': boolean_field.required,
                'additional_form_content': None,
                'additional_form_content_data': None,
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
        option_field = form_models.OptionField.objects.get(mapping='option-test-field-1')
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

        option1 = form_models.Option.objects.get(label='Option 1')
        option2 = form_models.Option.objects.get(label='Option 2')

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
                'order': option_field.order,
                'type': option_field.type,
                'required': option_field.required,
                'weight': str(option_field.weight),
                'multi_select': False,
                'options': [
                    {
                        'base_option': {
                            'field': option1.base_option.field.id,
                            'id': option1.base_option.id,
                            'label': option1.base_option.label,
                            'order': option1.base_option.order,
                            'value': option1.base_option.value,
                            'score': option1.base_option.score,
                        },
                        'field': option1.field.pk,
                        'hide': option1.hide,
                        'id': option1.pk,
                        'label': option1.label,
                        'mapping': option1.mapping,
                        'order': option1.order,
                        'scrub': option1.scrub,
                        'score': option1.score,
                    },
                    {
                        'base_option': {
                            'field': option2.base_option.field.id,
                            'id': option2.base_option.id,
                            'label': option2.base_option.label,
                            'order': option2.base_option.order,
                            'value': option2.base_option.value,
                            'score': option2.base_option.score
                        },
                        'field': option2.field.pk,
                        'hide': option2.hide,
                        'id': option2.pk,
                        'label': option2.label,
                        'mapping': option2.mapping,
                        'order': option2.order,
                        'scrub': option2.scrub,
                        'score': option2.score
                    },
                ],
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
        test_form = form_models.Form.objects.create()

        additional_content_double_opt = form_models.AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...')

        base_double_opt_in_bool = form_models.BaseBooleanField.objects.create(
            name='double_opt_in', label='Double Opt In',
            type=constants.FIELD_TYPE_CHECKBOX)
        double_opt_in_bool = form_models.BooleanField.clone_base_field(
            form=test_form, order=0,
            base_field=base_double_opt_in_bool)
        double_opt_in_bool.additional_form_content = additional_content_double_opt
        double_opt_in_bool.save()

        form_models.AdditionalFormContent.objects.create(
            form=test_form, additional_content_block='By submitting...')

        form_response = self.c.get('/api/forms/{}/'.format(test_form.pk))

        expected = FormSerializer(test_form).data
        self.assertEqual(form_response.json(), expected)

    def test_base_field_attribute(self):
        test_form = form_models.Form.objects.create()
        base_hidden_field = form_models.BaseHiddenField.objects.create(
            name="base_hidden_field",
            label="blank"
        )
        base_field_id = base_hidden_field.id
        hidden_field0 = form_models.HiddenField.objects.create(
            form=test_form,
            mapping="has_base_hidden_field",
            deliver=False,
            required=False,
            order=0,
            base_field=base_hidden_field
        )
        hidden_field1 = form_models.HiddenField.objects.create(
            form=test_form,
            mapping="doesnt_have_base_hidden_field",
            deliver=False,
            required=False,
            order=0
        )

        hidden_field0_serializer = HiddenFieldSerializer(hidden_field0).data
        hidden_field1_serializer = HiddenFieldSerializer(hidden_field1).data

        hidden_field0_data = {
            "id": hidden_field0.id,
            "mapping": "has_base_hidden_field",
            "deliver": "false",
            "required": "false",
            "form": test_form.id,
            "base_field": base_field_id
        }

        hidden_field1_data = {
            "mapping": "doesnt_have_base_hidden_field",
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

    def test_cloned_boolean_field_required(self):
        base_field = form_models.BaseBooleanField.objects.create(name='new-base-boolean-field',
                                                                 label='New Base Boolean Field',
                                                                 description='This is a base boolean field.',
                                                                 type=constants.FIELD_TYPE_CHECKBOX,
                                                                 required=True)
        form = form_models.Form.objects.create()

        cloned_boolean_field = form_models.BooleanField.clone_base_field(form=form_models.Form.objects.last(), order=1,
                                                                         base_field=base_field)

        cloned_boolean_field_data = BooleanFieldSerializer(cloned_boolean_field).data
        cloned_field_post_response = self.c.post('/api/boolean-fields/', data=cloned_boolean_field_data,
                                                 content_type='application/json')
        boolean_field = form_models.BooleanField.objects.last()

        expected_response = {
            "id": boolean_field.id,
            "contract": None,
            "mapping": "new-base-boolean-field",
            "order": boolean_field.order,
            "deliver": True,
            "form": boolean_field.form.id,
            "base_field": boolean_field.base_field.id,
            "label": "New Base Boolean Field",
            "required": True,
            "type": "checkbox",
            "additional_form_content": None,
            "additional_form_content_data": None,
        }
        self.assertEqual(cloned_field_post_response.json(), expected_response)

    def test_bulk_option_create_from_csv(self):
        # Creating a file to send to endpoint
        temp_csv_file = TemporaryFile()
        temp_csv_file.write(b'label,value,order\r\noption_one,1,1\r\noption_two,2,2')
        # This is returning the file "cursor" back to the start
        temp_csv_file.seek(0)
        data = {
            'base_field': self.base_option_field_secondary.pk,
            'csv_file': temp_csv_file
        }
        response = self.c.post(self.bulk_option_create_from_csv_url, data=data)
        # Deletes the temporary file
        temp_csv_file.close()
        expected_data = [
            {
                'field': self.base_option_field_secondary.pk,
                'label': 'option_one',
                'order': 1,
                'value': '1'
            },
            {
                'field': self.base_option_field_secondary.pk,
                'label': 'option_two',
                'order': 2,
                'value': '2'
            }
        ]
        self.assertEqual(response.json(), expected_data)

    def test_multi_select_option_fields(self):
        # create base option field with multi select
        base_multi_select_option = form_models.BaseOptionField.objects.create(
            name='multi_select_base_option',
            label='Multi Select Base Option',
            description='The first multi select field the world has ever seen (at least proton)',
            multi_select=True,
            type=constants.FIELD_TYPE_SELECT)

        # assert that radio's can't be multi select
        with self.assertRaises(form_exceptions.MultiSelectRadioException):
            form_models.BaseOptionField.objects.create(
                name='multi_select_base_option_radio',
                label='Multi Select Base Option Radio',
                description='Can\'t make a multi select with a radio :(',
                multi_select=True,
                type=constants.FIELD_TYPE_RADIO)

        # create base options
        base_option_1 = form_models.BaseOption.objects.create(
            field=base_multi_select_option,
            label="My first base option",
            value="base-option-1",
            order=0, score=33)
        base_option_2 = form_models.BaseOption.objects.create(
            field=base_multi_select_option,
            label="My second base option",
            value="base-option-2",
            order=0, score=33)
        base_option_3 = form_models.BaseOption.objects.create(
            field=base_multi_select_option,
            label="My third base option",
            value="base-option-3",
            order=0, score=33)

        # create buyer for form
        my_buyer = BuyerContract.objects.create(
            client=self.client,
            name='Multi Select Buyer',
            vertical=self.vertical)

        # clone base option field
        multi_select_option_field = form_models.OptionField.clone_base_field(
            my_buyer.form, 0, base_multi_select_option, 1)

        # check form is_vendable with options not passed as list
        data = {multi_select_option_field.base_field_name: multi_select_option_field.options.first().mapping}
        valid, exceptions = my_buyer.search_form_is_valid(data)
        self.assertFalse(valid)

        # check form is vendable with options passed as a list
        data = {
            multi_select_option_field.base_field_name:
                list(multi_select_option_field.options.values_list('mapping', flat=True))
        }
        valid, exceptions = my_buyer.search_form_is_valid(data)
        self.assertTrue(valid)


class InjectedFieldTests(FastTenantTestCase):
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
        injected_field = form_models.CreatedAtInjectedField.objects.create(
            form=self.buyer_contract.form,
            key='created_at',
            format='yyyy-mm-dd')

        serializer = CreatedAtInjectedFieldSerializer(data=injected_field)
        self.assertFalse(serializer.is_valid())

    def test_form_generate_injected_fields(self):
        key = 'created_at'
        form_models.CreatedAtInjectedField.objects.create(
            form=self.buyer_contract.form,
            key=key,
            format=self.testing_date_format)
        lead = Lead.objects.create()

        today = datetime.datetime.now().strftime(self.testing_date_format)
        expected = {key: today}
        actual = self.buyer_contract.form.generate_injected_fields(lead)

        self.assertEqual(expected.get(key), actual.get(key))

    def test_lead_data_attribute_injected_field(self):
        key = 'email'
        form_models.LeadDataInjectedField.objects.create(
            form=self.buyer_contract.form,
            key=key,
            lead_attribute='email')
        email_dict = {'email': 'testing123@gmail.com'}
        lead = Lead.objects.create(data={'lead_data': email_dict})
        actual = self.buyer_contract.form.generate_injected_fields(lead)

        self.assertEqual(email_dict.get(key), actual.get(key))

    def test_inherited_injected_fields(self):
        child_buyer = BuyerContract.objects.create(parent=self.buyer_contract,
                                                   client=self.client,
                                                   name='Child Buyer',
                                                   vertical=self.vertical)
        email_injected_field = form_models.LeadDataInjectedField.objects.create(
            form=child_buyer.form,
            key='Email',
            lead_attribute='email')
        created_at_injected_field = form_models.CreatedAtInjectedField.objects.create(
            form=self.buyer_contract.form,
            key='created_at',
            format=self.testing_date_format)
        expected_fields = form_models.InjectedField.objects.filter(
            pk__in=[email_injected_field.pk, created_at_injected_field.pk])

        actual_fields = child_buyer.form.get_inherited_injected_fields
        self.assertEqual(list(expected_fields.values_list('pk', flat=True)),
                         list(actual_fields.values_list('pk', flat=True)))


class DuplicateFieldExceptionTest(FastTenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')
        self.client = Client.objects.create(name='test_client')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='buyer contract 1', vertical=self.vertical)
        self.base_text_field = form_models.BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)
        self.base_option_field = form_models.BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)
        self.base_hidden_field = form_models.BaseHiddenField.objects.create(
            name='hidden-field-1',
            label='Hidden Field 1',
            description='Hidden Field 1',
            type=constants.FIELD_TYPE_HIDDEN)
        self.base_boolean_field = form_models.BaseBooleanField.objects.create(
            name='boolean-field-1',
            label='Boolean Field 1',
            description='Boolean Field 1',
            type=constants.FIELD_TYPE_RADIO)

    def test_duplicate_option_field_exception(self):
        form_models.OptionField.objects.create(label='Option Test Field 1',
                                               mapping='option-test-field-1',
                                               deliver=True,
                                               form=self.buyer_contract.form,
                                               base_field=self.base_option_field)

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            form_models.OptionField.objects.create(label='Option Test Field 1',
                                                   mapping='option-test-field-1',
                                                   deliver=True,
                                                   form=self.buyer_contract.form,
                                                   base_field=self.base_option_field)

    def test_duplicate_text_field_exception(self):
        form_models.TextField.objects.create(label='Text Test Field 1',
                                             mapping='text-test-field-1',
                                             deliver=True,
                                             form=self.buyer_contract.form,
                                             base_field=self.base_text_field)

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            form_models.TextField.objects.create(label='Text Test Field 1',
                                                 mapping='text-test-field-1',
                                                 deliver=True,
                                                 form=self.buyer_contract.form,
                                                 base_field=self.base_text_field)

    def test_duplicate_boolean_field_exception(self):
        form_models.BooleanField.objects.create(label='Boolean Test Field 1',
                                                mapping='boolean-test-field-1',
                                                deliver=True,
                                                form=self.buyer_contract.form,
                                                base_field=self.base_boolean_field)

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            form_models.BooleanField.objects.create(label='Boolean Test Field 1',
                                                    mapping='boolean-test-field-1',
                                                    deliver=True,
                                                    form=self.buyer_contract.form,
                                                    base_field=self.base_boolean_field)

    def test_duplicate_hidden_field_exception(self):
        form_models.HiddenField.objects.create(label='Hidden Test Field 1',
                                               mapping='hidden-test-field-1',
                                               deliver=True,
                                               form=self.buyer_contract.form,
                                               base_field=self.base_hidden_field)

        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            form_models.HiddenField.objects.create(label='Hidden Test Field 1',
                                                   mapping='hidden-test-field-1',
                                                   deliver=True,
                                                   form=self.buyer_contract.form,
                                                   base_field=self.base_hidden_field)


class AddDeleteFormFieldsBulkTest(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None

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

        # Create Base Fields
        self.base_boolean_field = form_models.BaseBooleanField.objects.create(
            name='base-boolean-field-1',
            label='Base Boolean Field 1',
            description='This is a base boolean field.',
            type=constants.FIELD_TYPE_CHECKBOX)
        self.base_option_field = form_models.BaseOptionField.objects.create(
            name='option-field-1',
            label='Option Field 1',
            description='Option Field 1',
            type=constants.FIELD_TYPE_SELECT)
        self.base_option_field_secondary = form_models.BaseOptionField.objects.create(
            name='option-field-2',
            label='Option Field 2',
            description='Option Field 2',
            type=constants.FIELD_TYPE_SELECT
        )
        self.base_text_field = form_models.BaseTextField.objects.create(
            name='text-field-1',
            label='Text Field 1',
            description='Text Field 1',
            type=constants.FIELD_TYPE_TEXT)
        self.base_hidden_field = form_models.BaseHiddenField.objects.create(
            name='hidden field',
            label='hidden-field')

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Create BaseFields
        self.base_text_field = form_models.BaseTextField.objects.create(
            name='text-field-2',
            label='Text Field 2',
            description='Text Field 2',
            type=constants.FIELD_TYPE_TEXT)
        self.base_hidden_field = form_models.BaseHiddenField.objects.create(
            name='hidden field 1',
            label='hidden-field 1')
        self.base_boolean_field = form_models.BaseBooleanField.objects.create(
            name='base-boolean-field-2',
            label='Base Boolean Field 2',
            description='This is a base boolean field',
            type=constants.FIELD_TYPE_CHECKBOX)
        self.base_option_field = form_models.BaseOptionField.objects.create(
            name='option-field-3',
            label='Option Field 3',
            description='Option Field 3',
            type=constants.FIELD_TYPE_SELECT)

        # Create Contracts
        self.buyer_contract1 = BuyerContract.objects.create(
            client=self.client,
            name='Parent',
            vertical=self.vertical
        )
        self.partner_contract = PartnerContract.objects.create(client=self.client, name="Parent",
                                                               status="active", vertical=self.vertical)
        self.apiintegration_contract = ApiIntegrationContract.objects.create(client=self.client, order=0, name="Parent",
                                                                             vertical=self.vertical)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.buyer_url = '/api/buyers/'
        self.create_text_fields_url = '/api/create-text-fields/buyers/'
        self.create_option_fields_url = '/api/create-option-fields/buyers/'
        self.delete_fields_url = '/api/delete-fields/buyers/'
        self.additional_form_content_double_opt_in_url = '/api/additional-form-content-double-opt-in/'

    def test_buyer_contract_form_field_add_delete(self):
        # Assert no form fields exist
        buyer_contract_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract.pk))
        self.assertFalse(buyer_contract_response.json().get('form').get('fields'))

        # Create base form fields
        self.base_text_first_name = form_models.BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT,
            name='First Name',
            label='first_name',
        )
        self.base_text_phone = form_models.BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT,
            name='Phone Number',
            label='phone',
        )
        self.base_option_state = form_models.BaseOptionField.objects.create(
            type=constants.FIELD_TYPE_SELECT,
            name='State',
            label='state',
        )
        self.base_option_gender = form_models.BaseOptionField.objects.create(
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
        base_text_field_first = form_models.BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT, name='first', label='First')
        base_text_field_last = form_models.BaseTextField.objects.create(
            type=constants.FIELD_TYPE_TEXT, name='last', label='Last')

        form_models.TextField.objects.create(form=form, base_field=base_text_field_first)
        form_models.TextField.objects.create(form=form, base_field=base_text_field_last)

        offercontract_form_pk = self.offer_contract.form.pk

        response = self.c.get(used_base_field_endpoint, {'form': offercontract_form_pk})
        expected_offercontract_data = {'parent': self.offer_contract.parent.pk,
                                       'id': self.offer_contract.pk,
                                       'name': self.offer_contract.name}
        expected_used_fields = [base_text_field_first.pk, base_text_field_last.pk]

        self.assertEqual(response.json()[0].get('offer_contract'), expected_offercontract_data)
        self.assertEqual(sorted(response.json()[1].get('used_fields')),
                         sorted(expected_used_fields))

    def test_inherited_form_fields(self):
        buyer_contract = BuyerContract.objects.create(client=self.client, name="Has Inherited", vertical=self.vertical,
                                                      parent=self.buyer_contract1)
        partner_contract = PartnerContract.objects.create(client=self.client, name="Has Inherited",
                                                          parent=PartnerContract.objects.first(),
                                                          vertical=self.vertical)
        apiintegration_contract = ApiIntegrationContract.objects.create(client=self.client, order=0,
                                                                        name="Has Inherited", vertical=self.vertical,
                                                                        parent=ApiIntegrationContract.objects.first())
        offer_contract = OfferContract.objects.create(client=self.client, name="Has Inherited", status="active",
                                                      offer_data={"product_id": self.product.id}, parent=buyer_contract)

        buyer_form_data = FormSerializer(buyer_contract.form)
        partner_form_data = FormSerializer(partner_contract.form)
        apiintegration_form_data = FormSerializer(apiintegration_contract.form)
        offer_form_data = FormSerializer(offer_contract.parent.form)

        buyer_forms = buyer_form_data.data.get('inherited_forms')
        buyer_inherited_forms = []
        for form in buyer_forms:
            buyer_inherited_forms.append(dict(form))

        partner_forms = partner_form_data.data.get('inherited_forms')
        partner_inherited_forms = []
        for form in partner_forms:
            partner_inherited_forms.append(dict(form))

        apiintegration_forms = apiintegration_form_data.data.get('inherited_forms')
        apiintegration_inherited_forms = []
        for form in apiintegration_forms:
            apiintegration_inherited_forms.append(dict(form))

        offer_forms = offer_form_data.data.get('inherited_forms')
        offer_inherited_forms = []
        offer_inherited_forms.append(offer_form_data.data)
        for form in offer_forms:
            offer_inherited_forms.append(dict(form))

        buyer_form_json = {
            "id": buyer_contract.id,
            "injected_fields": [],
            "additional_form_content": [],
            "buyer_contract": None,
            "offer_contract": None,
            "apiintegration_contract": None,
            "inherited_forms": [{'id': buyer_contract.parent.form.id, 'fields': [], 'injected_fields': [],
                                 'additional_form_content': [],
                                 'buyer_contract': self.buyer_contract1.id, 'offer_contract': None,
                                 'apiintegration_contract': None}]
        }
        partner_form_json = {
            "id": partner_contract.id,
            "injected_fields": [],
            "additional_form_content": [],
            "buyer_contract": None,
            "offer_contract": None,
            "apiintegration_contract": None,
            "inherited_forms": [{'id': partner_contract.parent.form.id,
                                 'buyer_contract': None,
                                 'offer_contract': None,
                                 'apiintegration_contract': None,
                                 'injected_fields': [],
                                 'fields': [],
                                 'additional_form_content': [],
                                 }]
        }
        # partner_data = json.JSONDecoder(object_pairs_hook=OrderedDict).decode(partner_form_json)
        apiintegration_form_json = {
            "id": apiintegration_contract.id,
            "injected_fields": [],
            "additional_form_content": [],
            "buyer_contract": "null",
            "offer_contract": "null",
            "apiintegration_contract": "null",
            "inherited_forms": [{'id': apiintegration_contract.parent.form.id,
                                 'buyer_contract': None,
                                 'offer_contract': None,
                                 'apiintegration_contract': apiintegration_contract.parent.id,
                                 'fields': [],
                                 'injected_fields': [],
                                 'additional_form_content': []}]
        }
        offer_form_json = {
            "id": offer_contract.id,
            "injected_fields": [],
            "additional_form_content": [],
            "buyer_contract": "null",
            "offer_contract": "null",
            "apiintegration_contract": "null",
            "inherited_forms": [{'id': offer_contract.parent.form.id,
                                 'buyer_contract': offer_contract.parent.id,
                                 'offer_contract': None,
                                 'apiintegration_contract': None,
                                 'fields': [],
                                 'injected_fields': [],
                                 'additional_form_content': [],
                                 'inherited_forms': [
                                     {'id': buyer_contract.parent.form.id, 'fields': [], 'injected_fields': [],
                                      'additional_form_content': [],
                                      'buyer_contract': self.buyer_contract1.id, 'offer_contract': None,
                                      'apiintegration_contract': None}
                                 ]},
                                {'id': buyer_contract.parent.form.id, 'fields': [], 'injected_fields': [],
                                 'additional_form_content': [],
                                 'buyer_contract': self.buyer_contract1.id, 'offer_contract': None,
                                 'apiintegration_contract': None}
                                ]
        }

        self.assertEqual(buyer_inherited_forms, buyer_form_json['inherited_forms'])
        self.assertEqual(partner_inherited_forms, partner_form_json['inherited_forms'])
        self.assertEqual(apiintegration_inherited_forms, apiintegration_form_json['inherited_forms'])
        self.assertEqual(offer_inherited_forms, offer_form_json['inherited_forms'])

    def test_form_fields_bulk_update(self):
        base_option_field = form_models.BaseOptionField.objects.create(name='option_field',
                                                                       label='Option Field 1',
                                                                       description='Option Field 1',
                                                                       type=constants.FIELD_TYPE_SELECT)
        text_field = form_models.TextField.objects.create(label='Bulk Update Text',
                                                          mapping='bulk-update-text',
                                                          deliver=True,
                                                          form=self.buyer_contract.form,
                                                          base_field=self.base_text_field,
                                                          required=True)
        option_field = form_models.OptionField.objects.create(form=self.buyer_contract.form,
                                                              base_field=base_option_field,
                                                              label='Bulk Update Option',
                                                              mapping='bulk-update-option',
                                                              deliver=True,
                                                              required=True)
        boolean_field = form_models.BooleanField.objects.create(label='Bulk Update Boolean',
                                                                mapping='bulk-update-boolean',
                                                                deliver=True,
                                                                form=self.buyer_contract.form,
                                                                base_field=self.base_boolean_field)
        hidden_field = form_models.HiddenField.objects.create(form=self.buyer_contract.form,
                                                              mapping="bulk-update-hidden",
                                                              deliver=True,
                                                              required=True,
                                                              order=0,
                                                              base_field=self.base_hidden_field)
        url = '/api/form-fields-bulk-update/'
        test1 = [{"id": text_field.pk,
                  "form": text_field.form.pk,
                  "label": "New Label",
                  "mapping": "New Mapping",
                  "order": 0,
                  "deliver": False,
                  "required": False,
                  "base_field": text_field.base_field.pk},
                 {"id": option_field.pk,
                  "label": "Mew Label",
                  "mapping": "New Mapping"},
                 {"id": hidden_field.pk,
                  "deliver": False,
                  "required": False,
                  "base_field": hidden_field.base_field.pk,
                  "order": 5
                  },
                 {"id": boolean_field.pk,
                  "label": "Meww Label",
                  "mapping": "Map of the Kat Kingdom",
                  "deliver": False}]
        response1 = self.c.post(url, test1, content_type='application/json')
        text_field.refresh_from_db()
        option_field.refresh_from_db()
        hidden_field.refresh_from_db()
        boolean_field.refresh_from_db()
        expected_response1 = [{"id": text_field.pk,
                               "contract": text_field.form.buyer_contract,
                               "mapping": text_field.mapping,
                               "base_field": text_field.base_field.pk,
                               "type": text_field.type,
                               "label": text_field.label,
                               "order": text_field.order,
                               "deliver": text_field.deliver,
                               "required": text_field.required,
                               "form": self.buyer_contract.form.pk},
                              {"id": option_field.pk,
                               "options": [],
                               "inactive_options": [],
                               "contract": self.buyer_contract.pk,
                               "mapping": option_field.mapping,
                               "base_field": option_field.base_field.pk,
                               "label": option_field.label,
                               "order": option_field.order,
                               "deliver": option_field.deliver,
                               "type": option_field.type,
                               "required": option_field.required,
                               "weight": "0.00",
                               "multi_select": option_field.multi_select,
                               "form": self.buyer_contract.form.pk},
                              {"id": hidden_field.pk,
                               "mapping": hidden_field.mapping,
                               "base_field": hidden_field.base_field.pk,
                               "contract": self.buyer_contract.pk,
                               "type": hidden_field.type,
                               "deliver": hidden_field.deliver,
                               "required": hidden_field.required,
                               "value": hidden_field.value,
                               "form": self.buyer_contract.form.pk},
                              {"id": boolean_field.pk,
                               "mapping": boolean_field.mapping,
                               "base_field": boolean_field.base_field.pk,
                               "contract": self.buyer_contract.pk,
                               "label": boolean_field.label,
                               "order": boolean_field.order,
                               "deliver": boolean_field.deliver,
                               "type": boolean_field.type,
                               "required": boolean_field.required,
                               "form": self.buyer_contract.form.pk,
                               "additional_form_content": boolean_field.additional_form_content,
                               "additional_form_content_data": None}]
        test2 = [{"id": text_field.pk}]
        response2 = self.c.post(url, test2, content_type='application/json')
        expected_response2 = [{"error": "Pass at least one attribute to update."}]
        self.assertEqual(response1.json(), expected_response1)
        self.assertEqual(response2.json(), expected_response2)

    def test_option_bulk_update(self):
        # Create OptionField
        option_field = form_models.OptionField.objects.create(label='Option Test Field 1',
                                                              mapping='option-test-field-1',
                                                              deliver=True,
                                                              form=self.buyer_contract.form,
                                                              base_field=self.base_option_field)

        # Create BaseOptions and Options
        base_option_1 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 1",
            value="base-option-1",
            order=0)
        base_option_2 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 2",
            value="base-option-2",
            order=1)
        option_1 = form_models.Option.objects.create(
            order=0, label='1995', mapping='1995', scrub=True,
            field=option_field, base_option=base_option_1)
        option_2 = form_models.Option.objects.create(
            order=1, label='1996', mapping='1996', scrub=False,
            field=option_field, base_option=base_option_2)

        url = '/api/option-bulk-update/'
        test1 = [{"id": option_1.pk,
                  "order": 2,
                  "label": "New Label",
                  "mapping": "Mew Mapping",
                  "scrub": False,
                  "hide": True,
                  "score": 35},
                 {"id": option_2.pk,
                  "order": 2,
                  "label": "New Label",
                  "mapping": "Mew Mapping",
                  "scrub": False,
                  "hide": True,
                  "score": 35}]
        response1 = self.c.post(url, test1, content_type='application/json')
        option_1.refresh_from_db()
        option_2.refresh_from_db()
        expected_response1 = [{"id": option_1.pk,
                               "base_option": {"id": option_1.base_option.pk,
                                               "label": option_1.base_option.label,
                                               "value": option_1.base_option.value,
                                               "order": option_1.base_option.order,
                                               "score": option_1.base_option.score,
                                               "field": option_1.base_option.field.pk},
                               "order": option_1.order,
                               "mapping": option_1.mapping,
                               "label": option_1.label,
                               "scrub": option_1.scrub,
                               "hide": option_1.hide,
                               "score": option_1.score,
                               "field": option_1.field.pk},
                              {"id": option_2.pk,
                               "base_option": {"id": option_2.base_option.pk,
                                               "label": option_2.base_option.label,
                                               "value": option_2.base_option.value,
                                               "order": option_2.base_option.order,
                                               "score": option_2.base_option.score,
                                               "field": option_2.base_option.field.pk},
                               "order": option_2.order,
                               "mapping": option_2.mapping,
                               "label": option_2.label,
                               "scrub": option_2.scrub,
                               "hide": option_2.hide,
                               "score": option_2.score,
                               "field": option_2.field.pk}]
        test2 = [{"id": option_1.pk}]
        response2 = self.c.post(url, test2, content_type='application/json')
        expected_response2 = [{"error": "Pass at least one attribute to update."}]
        self.assertEqual(response1.json(), expected_response1)
        self.assertEqual(response2.json(), expected_response2)

    def test_base_option_bulk_update(self):
        # Create BaseOptions and Options
        base_option_1 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 1",
            value="base-option-1",
            order=0)
        base_option_2 = form_models.BaseOption.objects.create(
            field=self.base_option_field,
            label="Base Option 2",
            value="base-option-2",
            order=1)
        url = '/api/base-option-bulk-update/'
        test1 = [{"id": base_option_1.pk,
                  "type": "select",
                  "weight": 0.75,
                  "multi_select": False,
                  "label": "Mew Label",
                  "required": True},
                 {"id": base_option_2.pk,
                  "label": "Miaow",
                  "type": "select",
                  "required": False}]
        response1 = self.c.post(url, test1, content_type='application/json')
        base_option_1.refresh_from_db()
        base_option_2.refresh_from_db()
        expected_response1 = [{"id": base_option_1.pk,
                               "label": base_option_1.label,
                               "value": base_option_1.value,
                               "order": base_option_1.order,
                               "score": base_option_1.score,
                               "field": base_option_1.field.pk},
                              {"id": base_option_2.pk,
                               "label": base_option_2.label,
                               "value": base_option_2.value,
                               "order": base_option_2.order,
                               "score": base_option_2.score,
                               "field": base_option_2.field.pk}]
        test2 = [{"id": base_option_1.pk}]
        response2 = self.c.post(url, test2, content_type='application/json')
        expected_response2 = [{"error": "Pass at least one attribute to update."}]
        self.assertEqual(response1.json(), expected_response1)
        self.assertEqual(response2.json(), expected_response2)

    def test_name_mutable(self):
        text_url = '/api/base-text-fields/{}/'.format(self.base_text_field.pk)
        text_data = {"name": "piggy",
                     "label": "Sanskriti",
                     "description": "",
                     "required": False,
                     "override_id": "",
                     "type": "text"}
        text_response = self.c.put(text_url, text_data, content_type='application/json')
        self.base_text_field.refresh_from_db()
        expected_text_response = {"id": self.base_text_field.id,
                                  "name": self.base_text_field.name,
                                  "label": self.base_text_field.label,
                                  "description": self.base_text_field.description,
                                  "required": self.base_text_field.required,
                                  "override_id": self.base_text_field.override_id,
                                  "name_mutable": self.base_text_field.name_mutable,
                                  "type": self.base_text_field.type}
        self.assertEqual(text_response.json(), expected_text_response)

        hidden_url = '/api/base-hidden-fields/{}/'.format(self.base_hidden_field.pk)
        hidden_data = {"name": "not_hidden_field",
                       "label": "Not This Label",
                       "type": "hidden"}
        hidden_response = self.c.put(hidden_url, hidden_data, content_type='application/json')
        self.base_hidden_field.refresh_from_db()
        expected_hidden_response = {"id": self.base_hidden_field.pk,
                                    "name": self.base_hidden_field.name,
                                    "label": self.base_hidden_field.label,
                                    "description": self.base_hidden_field.description,
                                    "required": self.base_hidden_field.required,
                                    "override_id": self.base_hidden_field.override_id,
                                    "name_mutable": self.base_hidden_field.name_mutable,
                                    "type": self.base_hidden_field.type}
        self.assertEqual(hidden_response.json(), expected_hidden_response)

        option_url = '/api/base-option-fields/{}/'.format(self.base_option_field.pk)
        option_data = {"name": "new_name",
                       "label": "New Name",
                       "type": "select"}
        option_response = self.c.put(option_url, option_data, content_type='application/json')
        self.base_option_field.refresh_from_db()
        expected_option_response = {"id": self.base_option_field.pk,
                                    "name": self.base_option_field.name,
                                    "label": self.base_option_field.label,
                                    "description": self.base_option_field.description,
                                    "required": self.base_option_field.required,
                                    "override_id": self.base_option_field.override_id,
                                    "name_mutable": self.base_option_field.name_mutable,
                                    "type": self.base_option_field.type,
                                    "weight": "0.00",
                                    "multi_select": self.base_option_field.multi_select,
                                    "base_options": []}
        self.assertEqual(option_response.json(), expected_option_response)

        boolean_url = '/api/base-boolean-fields/{}/'.format(self.base_boolean_field.pk)
        boolean_data = {"name": "sanskriti",
                        "label": "New Name",
                        "type": "checkbox"}
        boolean_response = self.c.put(boolean_url, boolean_data, content_type='application/json')
        self.base_boolean_field.refresh_from_db()
        expected_boolean_response = {"id": self.base_boolean_field.pk,
                                     "name": self.base_boolean_field.name,
                                     "label": self.base_boolean_field.label,
                                     "description": self.base_boolean_field.description,
                                     "required": self.base_boolean_field.required,
                                     "override_id": self.base_boolean_field.override_id,
                                     "name_mutable": self.base_boolean_field.name_mutable,
                                     "type": self.base_boolean_field.type}
        self.assertEqual(boolean_response.json(), expected_boolean_response)

        self.base_text_field.name_mutable = False
        self.base_hidden_field.name_mutable = False
        self.base_option_field.name_mutable = False
        self.base_boolean_field.name_mutable = False
        self.base_text_field.save()
        self.base_hidden_field.save()
        self.base_boolean_field.save()
        self.base_option_field.save()

        text_url = '/api/base-text-fields/{}/'.format(self.base_text_field.pk)
        text_data = {"name": "sunny",
                     "label": "Sunny",
                     "description": "",
                     "required": False,
                     "override_id": "",
                     "type": "text"}
        text_response = self.c.put(text_url, text_data, content_type='application/json')
        self.base_text_field.refresh_from_db()
        text_error_message = {"detail": "Name for BaseField {} cannot be changed since name_mutable is false."
            .format(self.base_text_field.pk)}
        self.assertEqual(text_response.json(), text_error_message)

        hidden_url = '/api/base-hidden-fields/{}/'.format(self.base_hidden_field.pk)
        hidden_data = {"name": "pro_tip",
                       "label": "Pro Tip",
                       "type": "hidden"}
        hidden_response = self.c.put(hidden_url, hidden_data, content_type='application/json')
        self.base_hidden_field.refresh_from_db()
        hidden_error_message = {"detail": "Name for BaseField {} cannot be changed since name_mutable is false."
            .format(self.base_hidden_field.pk)}
        self.assertEqual(hidden_response.json(), hidden_error_message)

        option_url = '/api/base-option-fields/{}/'.format(self.base_option_field.pk)
        option_data = {"name": "moony",
                       "label": "Moony",
                       "type": "select"}
        option_response = self.c.put(option_url, option_data, content_type='application/json')
        self.base_option_field.refresh_from_db()
        option_error_message = {"detail": "Name for BaseField {} cannot be changed since name_mutable is false."
            .format(self.base_option_field.pk)}
        self.assertEqual(option_response.json(), option_error_message)

        boolean_url = '/api/base-boolean-fields/{}/'.format(self.base_boolean_field.pk)
        boolean_data = {"name": "table_lamb",
                        "label": "Table Lamb",
                        "type": "checkbox"}
        boolean_response = self.c.put(boolean_url, boolean_data, content_type='application/json')
        self.base_boolean_field.refresh_from_db()
        boolean_error_message = {
            "detail": "Name for BaseField {} cannot be changed since name_mutable is false.".format(
                self.base_boolean_field.pk)
        }
        self.assertEqual(boolean_response.json(), boolean_error_message)

    def test_additional_form_content_double_opt_in_list_default(self):
        """
        Test to assert that when `default=True` gets passed to /api/additional-form-content-double-opt-in/
        it will only return the default AdditionalFormContentDoubleOptIn
        """

        double_opt_in_content = form_models.AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...')
        default_double_opt_in_content = form_models.AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...', default=True)

        non_default_response = self.c.get(self.additional_form_content_double_opt_in_url)
        self.assertEqual(len(non_default_response.json()), 2)

        default_response = self.c.get(self.additional_form_content_double_opt_in_url, data={'default': True})
        self.assertTrue(default_response.json()[0].get('default'))

    def test_additional_form_content_double_opt_in_default_signal(self):
        """
        Test that when default is set to True on an AdditionalFormContentDoubleOptIn Instance that
        all other instances default get's set to False
        """
        double_opt_in_content = form_models.AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...')
        default_double_opt_in_content = form_models.AdditionalFormContentDoubleOptIn.objects.create(
            additional_content_block='By checking the box...', default=True)

        double_opt_in_content.default = True
        double_opt_in_content.save()

        self.assertFalse(
            form_models.AdditionalFormContentDoubleOptIn.objects.get(id=default_double_opt_in_content.id).default)
        self.assertTrue(double_opt_in_content.default)

        default_double_opt_in_content.default = True
        default_double_opt_in_content.save()
        self.assertFalse(form_models.AdditionalFormContentDoubleOptIn.objects.get(id=double_opt_in_content.id).default)
        self.assertTrue(default_double_opt_in_content.default)
