import json

from datetime import datetime
from django.contrib.auth.models import User
from django.test import Client, TestCase
from forms import constants
from forms.models import Form, BaseOption, BaseOptionField, BaseTextField, OptionField, TextField


# class CloneTextFieldTest(TestCase):
#     def setUp(self):
#         self.form = Form.objects.create()
#         self.base_text_field = BaseTextField.objects.create(
#             name="testing-text-field",
#             label="Testing Base Text Field",
#             description="A test of the BaseTextField",
#             created_at=datetime.now(),
#             updated_at=datetime.now(),
#             type=constants.FIELD_TYPE_TEXT)
#         self.text_field = TextField.clone_base_field(self.form,
#                                                      self.base_text_field)
#
#     def test_clone_text_field(self):
#         self.assertIsInstance(self.text_field, TextField)
#         self.assertEqual(self.base_text_field.name,
#                          self.text_field.base_field_name)
#
#
# class CloneOptionFieldTest(TestCase):
#     def setUp(self):
#         self.form = Form.objects.create()
#         self.base_option_field = BaseOptionField.objects.create(
#             name="testing-option-field",
#             label="Testing Base Option Field",
#             description="A test of the BaseOptionField",
#             created_at=datetime.now(),
#             updated_at=datetime.now(),
#             type=constants.FIELD_TYPE_SELECT)
#         self.base_option1 = BaseOption.objects.create(
#             field=self.base_option_field,
#             label="Base Option 1",
#             value="base-option-1",
#             order=1,
#             created_at=datetime.now(),
#             updated_at=datetime.now())
#         self.base_option2 = BaseOption.objects.create(
#             field=self.base_option_field,
#             label="Base Option 2",
#             value="base-option-2",
#             order=2,
#             created_at=datetime.now(),
#             updated_at=datetime.now())
#         self.base_option3 = BaseOption.objects.create(
#             field=self.base_option_field,
#             label="Base Option 3",
#             value="base-option-3",
#             order=3,
#             created_at=datetime.now(),
#             updated_at=datetime.now())
#         self.option_field = OptionField.clone_base_field(self.form,
#                                                          self.base_option_field)
#
#     def test_clone_option_field(self):
#         self.assertIsInstance(self.option_field, OptionField)
#         self.assertEqual(self.base_option_field.name,
#                          self.option_field.base_field_name)


class CreateFormApiTest(TestCase):
    def setUp(self):
        User.objects.create_user('test', email=None, password='test')
        self.c = Client()
        self.c.login(username='test', password='test')

    def test_api_form_create(self):
        form_create_response = self.c.post('/api/forms/', {})
        self.assertEqual(
            json.loads(json.dumps(form_create_response.json())),
            {
                "fields": []
            }
        )


class CreateTextFieldApiTest(TestCase):
    def setUp(self):
        User.objects.create_user(username='test', email=None, password='test')
        self.c = Client()
        self.c.login(username='test', password='test')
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


class CreateOptionFieldApiTest(TestCase):
    def setUp(self):
        User.objects.create_user(username='test', email=None, password='test')
        self.c = Client()
        self.c.login(username='test', password='test')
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
