from buyers import constants as buyer_constants
from contracts.response_parsers.base_response_parser import BaseResponseParser


class Zapier(BaseResponseParser):
    def parse(self, response):
        print(response)
        return self.response_json(response)

    @staticmethod
    def is_successful(parsed_response):
        print(parsed_response)
        if parsed_response.get('status') == buyer_constants.ZAPIER_SUCCESS_VALUE:
            return True
        return False
