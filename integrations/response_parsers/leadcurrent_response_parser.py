from contracts.response_parsers.base_response_parser import BaseResponseParser


class LeadCurrentResponseParser(BaseResponseParser):
    def parse(self, response):
        return self.response_json(response)

    @staticmethod
    def is_successful(parsed_response):
        if isinstance(parsed_response, list):
            parsed_response = parsed_response[0]
        if parsed_response.get('success'):
            return True
        return False
