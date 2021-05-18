import threading
import urllib.parse

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE eval() BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController


class SearchAggregator:
    def __init__(self, api_contracts, search_params):
        self.api_contracts = api_contracts
        self.search_params = search_params
        self.threads = []
        self.external_results = {
            'external_results': [],
            'errors': []
        }

    def handle_controller(self, api_contract, controller):
        try:
            controller_instance = eval(controller)(self.search_params, api_contract)
            controller_instance.search()

            if controller_instance.parsed_response:
                self.external_results['external_results'].append({
                    api_contract.apiintegration.name: controller_instance.parsed_response
                })
            if controller_instance.errors:
                # TODO may have to try/except here and just return encoded body if we hit exception block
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

    def thread_search(self):
        # do we need source_url_exists?

        for api_contract in self.api_contracts:
            process = threading.Thread(
                target=self.handle_controller,
                args=(api_contract, api_contract.apiintegration.api_name.controller))
            process.start()
            self.threads.append(process)

        for process in self.threads:
            process.join()
        return self.external_results
