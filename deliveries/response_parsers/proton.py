import json

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return json.loads(response.content)

        except (json.JSONDecodeError, AttributeError):
            return response

    @staticmethod
    def is_successful(parsed_response):
        if parsed_response.get('success'):
            return True
        return False
