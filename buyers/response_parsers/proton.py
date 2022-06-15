import json

from contracts.response_parsers.base_response_parser import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        return self.response_json(response)

    @staticmethod
    def is_successful(parsed_response):
        if parsed_response.get('success'):
            return True
        return False
