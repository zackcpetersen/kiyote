import threading

from integrations import utils as integration_utils
from search import exceptions as search_exceptions

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.controllers.leadhoop.forms import LeadHoopSearchForm


class SearchAggregator:
    def __init__(self, api_contracts, raw_search_params):
        self.api_contracts = api_contracts
        self.raw_search_params = raw_search_params
        self.threads = []
        self.controller_results = []
        self.external_results = {
            'api_results': [],
            'errors': []
        }

    def thread_search(self):
        # todo do we need source_url_exists?
        for api_contract in self.api_contracts.order_by('order'):
            if hasattr(api_contract, 'apiintegration'):
                controller = api_contract.apiintegration.api_name.controller
                search_fields = self.get_search_fields(api_contract)
                process = threading.Thread(
                    target=self.handle_controller,
                    args=(api_contract, controller, search_fields))
                process.start()
                self.threads.append(process)

        for process in self.threads:
            process.join()

    def get_search_fields(self, api_contract):
        controller_form_class = api_contract.apiintegration.api_name.form
        controller_form = eval(controller_form_class)(data=self.raw_search_params, contract=api_contract)
        if controller_form.is_valid():
            contract_form_data = self.get_contract_form_fields(api_contract)
            return {**contract_form_data, **controller_form.custom_clean()}
        raise search_exceptions.ControllerFormException(controller_form.errors)

    @staticmethod
    def get_contract_form_fields(api_contract):
        if api_contract.form:
            # TODO check that this works with hidden field functionality
            data = {field.base_field_name: field.value for field in
                    api_contract.form.fields.all() if hasattr(field, 'value')}
            static_form = api_contract.form.generate(data=data)
            if static_form.is_valid():
                return static_form.cleaned_data
            else:
                raise search_exceptions.ControllerFormException(static_form.errors)
        return {}

    def handle_controller(self, api_contract, controller, search_fields):
        try:
            controller_instance = eval(controller)(search_fields, api_contract)
            # TODO everything below may be able to go if everything is handled in models
            self.controller_results.append(controller_instance)
            if controller_instance.parsed_response:
                self.external_results['api_results'].append({
                    api_contract.apiintegration.name: controller_instance.parsed_response
                })
            if controller_instance.errors:
                request_params = integration_utils.parse_request_body(
                    controller_instance.response.request.body)
                self.external_results['errors'].append({
                    api_contract.apiintegration.name: {
                        'errors': controller_instance.errors,
                        'raw_request_params': request_params
                    }
                })
        except Exception as e:
            print(e)
            # TODO this may be too much to include in API, but keeping for now
            self.external_results['errors'].append({'internal_error': str(e)})
