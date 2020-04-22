import json

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return json.loads(
                response.content).get('success'), json.loads(
                response.content).get('data')

        except (json.JSONDecodeError, AttributeError):
            return False, response
