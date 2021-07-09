import threading

from search import exceptions as search_exceptions

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadcurrent.controller import LeadCurrentController
from integrations.controllers.leadhoop.controller import LeadHoopController

from integrations.controllers.leadcurrent.forms import LeadCurrentSearchForm
from integrations.controllers.leadhoop.forms import LeadHoopSearchForm


class SearchAggregator:
    def __init__(self, integration_contracts, raw_search_params):
        self.integration_contracts = integration_contracts
        self.raw_search_params = raw_search_params
        self.threads = []
        self.controller_results = []
        self.external_results = {
            'api_results': [],
            'errors': []
        }

    def thread_search(self):
        for integration_contract in self.integration_contracts.order_by('order'):
            if hasattr(integration_contract, 'apiintegration'):
                controller = integration_contract.apiintegration.integration_type.controller
                search_fields = self.get_search_fields(integration_contract)
                process = threading.Thread(
                    target=self.handle_controller,
                    args=(integration_contract, controller, search_fields))
                process.start()
                self.threads.append(process)

        for process in self.threads:
            process.join()

    def get_search_fields(self, integration_contract):
        controller_form_class = integration_contract.apiintegration.integration_type.form
        controller_form = eval(controller_form_class)(data=self.raw_search_params, contract=integration_contract)
        if controller_form.is_valid():
            contract_form_data = self.get_contract_form_fields(integration_contract)
            return {**contract_form_data, **controller_form.custom_clean()}
        raise search_exceptions.ControllerFormException(controller_form.errors)

    @staticmethod
    def get_contract_form_fields(integration_contract):
        if integration_contract.form:
            # TODO check that this works with hidden field functionality
            data = {field.base_field_name: field.value for field in
                    integration_contract.form.fields.all() if hasattr(field, 'value')}
            static_form = integration_contract.form.generate(data=data)
            if static_form.is_valid():
                return static_form.cleaned_data
            else:
                raise search_exceptions.ControllerFormException(static_form.errors)
        return {}

    def handle_controller(self, integration_contract, controller, search_fields):
        controller_instance = eval(controller)(search_fields, integration_contract)
        self.controller_results.append(controller_instance)
        if controller_instance.parsed_response:
            self.external_results['api_results'].append({
                integration_contract.apiintegration.name: controller_instance.parsed_response
            })
        if controller_instance.errors:
            self.external_results['errors'].append({
                integration_contract.apiintegration.name: {
                    'errors': controller_instance.errors,
                    'raw_request_params': controller.parsed_request_body
                }
            })
