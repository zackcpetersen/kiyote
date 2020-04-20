from json import JSONDecodeError

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return response.json().get('data'), response.json().get('success')

        except JSONDecodeError:
            return response, False
