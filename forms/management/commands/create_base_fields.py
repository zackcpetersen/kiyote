import sys

from django.core.management.base import BaseCommand
from django_tenants.utils import get_tenant_model, tenant_context
from rest_framework.response import Response

from forms import models as form_models
from leads.forms import LeadDirectSubmissionForm
from forms.management.commands.constants import BOOLEAN_FIELD_TYPES, OPTION_FIELD_TYPES, TEXT_FIELD_TYPES
from search.forms import SearchForm


class Command(BaseCommand):
    help = 'Creates BaseFields for SearchForm and LeadDirectSubmissionForm fields'

    def __init__(self):
        self.search_form = SearchForm()
        self.direct_submit_form = LeadDirectSubmissionForm()

    def handle(self, *args, **kwargs):
        tenant = get_tenant_model().objects.get(schema_name='neutron')
        with tenant_context(tenant):
            self.create_form_fields()

            sys.stdout.write(
                'Successfully created base fields for SearchForm and LeadDirectSubmissionForm')

    def create_form_fields(self):
        fields = {**self.search_form.fields, **self.direct_submit_form.fields}
        for field in fields:
            if fields.get(field).__class__.__name__ in TEXT_FIELD_TYPES:
                form_models.BaseTextField.objects.create(name=field,
                                                         label=fields.get(field).label,
                                                         type='text',
                                                         name_mutable=False)
            elif fields.get(field).__class__.__name__ in BOOLEAN_FIELD_TYPES:
                form_models.BaseBooleanField.objects.create(name=field,
                                                            label=fields.get(field).label,
                                                            type='boolean',
                                                            name_mutable=False)
            elif fields.get(field).__class__.__name__ in OPTION_FIELD_TYPES:
                form_models.BaseOptionField.objects.create(name=field,
                                                           label=fields.get(field).label,
                                                           type='option',
                                                           name_mutable=False)
            else:
                return Response(status=400, data='Form field is not a valid field type.')
