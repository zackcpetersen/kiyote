from contracts.response_parsers.base_response_parser import BaseResponseParser


class MockResponseParser(BaseResponseParser):
    def parse(self, response):
        return response

    @staticmethod
    def is_successful(parsed_response):
        return parsed_response.get('success')


class MockResponseTestingParser(MockResponseParser):
    @staticmethod
    def is_successful(parsed_response):
        return parsed_response.get('testing')
