from django.core.management.base import BaseCommand

from forms import models as form_models

class Command(BaseCommand):
    help = ''

    def handle(self, *args, **kwargs):
        self.create_search_form_fields()
        self.create_direct_submit_form_fields()

    def create_search_form_fields(self):

        pass

    def create_direct_submit_form_fields(self):
        
        pass
