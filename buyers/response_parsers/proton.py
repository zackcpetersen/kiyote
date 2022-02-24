import json

from contracts.response_parsers.base_response_parser import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return json.loads(response.content)

        except (json.JSONDecodeError, AttributeError):
            return response.text

    @staticmethod
    def is_successful(parsed_response):
        if parsed_response.get('success'):
            return True
        return False
