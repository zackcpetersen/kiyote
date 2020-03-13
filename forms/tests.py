from datetime import datetime
from django.test import TestCase
from forms import constants
from forms.models import Form, BaseOption, BaseOptionField, BaseTextField, OptionField, TextField


class CloneTextFieldTest(TestCase):
    def setUp(self):
        self.form = Form.objects.create()
        self.base_text_field = BaseTextField.objects.create(
            name="testing-text-field",
            label="Testing Base Text Field",
            description="A test of the BaseTextField",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            type=constants.FIELD_TYPE_TEXT)
        self.text_field = TextField.clone_base_field(self.form,
                                                     self.base_text_field)

    def test_clone_text_field(self):
        self.assertIsInstance(self.text_field, TextField)
        self.assertEqual(self.base_text_field.name,
                         self.text_field.base_field_name)


class CloneOptionFieldTest(TestCase):
    def setUp(self):
        self.form = Form.objects.create()
        self.base_option_field = BaseOptionField.objects.create(
            name="testing-option-field",
            label="Testing Base Option Field",
            description="A test of the BaseOptionField",
            created_at=datetime.now(),
            updated_at=datetime.now(),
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
        self.option_field = OptionField.clone_base_field(self.form,
                                                         self.base_option_field)

    def test_clone_option_field(self):
        self.assertIsInstance(self.option_field, OptionField)
        self.assertEqual(self.base_option_field.name,
                         self.option_field.base_field_name)
