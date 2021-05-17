class SearchAggregator:
    def __init__(self, api_contracts, search_params):
        self.api_contracts = api_contracts
        self.search_params = search_params

    # TODO threading - https://docs.python.org/3/library/threading.html
    # tutorial - https://www.youtube.com/watch?v=cdPZ1pJACMI&ab_channel=TechWithTim
    def search(self):
        external_results = {}
        # source_url_exists?
        for api_contract in self.api_contracts:
            integration = api_contract.apiintegration.api_name
            controller = eval(integration.controller)(self.search_params, api_contract)

            results = {}
            if controller.parsed_response:
                results[api_contract.apiintegration.name] = controller.parsed_response
            if controller.errors:
                results[api_contract.apiintegration.name]['errors'] = controller.errors
            results = controller.parsed_response if controller.parsed_response else controller.errors
            external_results['external_results'].append(results)

            # dedupe mappings?
            # remove disabled_brands?
        return external_results
