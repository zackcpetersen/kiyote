from json import JSONDecodeError

from deliveries.response_parsers.base import BaseResponseParser


class Proton(BaseResponseParser):
    def parse(self, response):
        if response.status_code == 200:
            json_response = response.json()
            success = json_response.get('success')
            data = json_response.get('data')
            return data, success

        try:
            return response.json().get('data'), response.json().get('success')
        except JSONDecodeError:
            return response, False
