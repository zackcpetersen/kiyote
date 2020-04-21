from json import JSONDecodeError

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        try:
            return response.json()

        except JSONDecodeError:
            return response
