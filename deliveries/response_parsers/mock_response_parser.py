from deliveries.response_parsers.base import BaseResponseParser


class MockResponseParser(BaseResponseParser):
    def parse(self, response):
        return response

    @staticmethod
    def is_successful(parsed_response):
        return parsed_response.get('Success')
