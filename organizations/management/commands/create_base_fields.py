from django.core.management.base import BaseCommand

from forms import models as form_models

class Command(BaseCommand):
    help = ''

    def handle(self, *args, **kwargs):
        self.create_search_form_fields()
        self.create_direct_submit_form_fields()

    def create_search_form_fields(self):
        email = form_models.BaseTextField.objects.create()
        campaign = form_models.BaseTextField.objects.create()
        vertical = form_models.BaseTextField.objects.create()
        exclude_sister_brands_by_offer_id =
        ip_address = form_models.BaseTextField.objects.create()
        postal_code = form_models.BaseTextField.objects.create()


    def create_direct_submit_form_fields(self):
        offer_contract =
        campaign =
        email =
        postal_code = 

