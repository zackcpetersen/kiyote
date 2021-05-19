import threading
import urllib.parse

import django

from search import exceptions as search_exceptions

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.controllers.leadhoop.forms import LeadHoopSearchForm

django.setup()


class SearchAggregator:
    def __init__(self, api_contracts, raw_search_params):
        self.api_contracts = api_contracts
        self.raw_search_params = raw_search_params
        self.threads = []
        self.external_results = {
            'external_results': [],
            'errors': []
        }

    def handle_controller(self, api_contract, controller, search_fields):
        try:
            controller_instance = eval(controller)(search_fields, api_contract)
            if controller_instance.parsed_response:
                self.external_results['external_results'].append({
                    api_contract.apiintegration.name: controller_instance.parsed_response
                })
            if controller_instance.errors:
                # TODO may have to try/except here and just return raw body if we hit exception block
                request_params = urllib.parse.parse_qs(controller_instance.response.request.body)
                self.external_results['errors'].append({
                    api_contract.apiintegration.name: {
                        'errors': controller_instance.errors,
                        'raw_request_params': request_params
                    }
                })
        except Exception as e:
            # TODO this may be too much to include in API, but keeping for now
            self.external_results['errors'].append({'internal_error': str(e)})

    def get_search_fields(self, form_class):
        form = eval(form_class)(data=self.raw_search_params)
        if form.is_valid():
            return form.cleaned_data
        raise search_exceptions.ControllerFormException(form.errors)

    def thread_search(self):
        # todo do we need source_url_exists?
        for api_contract in self.api_contracts:
            controller = api_contract.apiintegration.api_name.controller
            search_fields = self.get_search_fields(api_contract.apiintegration.api_name.form)
            process = threading.Thread(
                target=self.handle_controller,
                args=(api_contract, controller, search_fields))
            process.start()
            self.threads.append(process)

        for process in self.threads:
            process.join()
        return self.external_results


# TODO may need to close db connections for threading? - workaround is instantiating objs before thread
#  https://stackoverflow.com/questions/8242837/django-multiprocessing-and-database-connections
#  new db connections - https://stackoverflow.com/questions/56733112/how-to-create-new-database-connection-in-django
#  django threading notes - https://zkkmin.com/2018/05/11/database-connection-leak-while-using-threads-in-django/
