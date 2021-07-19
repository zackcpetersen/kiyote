import json

from deliveries.base_response_parser import BaseResponseParser


class LeadHoopResponseParser(BaseResponseParser):
    def parse(self, response):
        try:
            return response.json()
        except json.JSONDecodeError:
            return response.content

    @staticmethod
    def is_successful(parsed_response):
        if parsed_response.get('success'):
            return True
        return False
