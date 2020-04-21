from json import JSONDecodeError

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return response.json().get('success'), response.json().get('data')

        except JSONDecodeError:
            return False, response
