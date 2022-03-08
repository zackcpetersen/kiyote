from contracts.response_parsers.base_response_parser import BaseResponseParser


class TestMockResponseParser(BaseResponseParser):
    def parse(self, response):
        return {'testing': True}

    @staticmethod
    def is_successful(parsed_response):
        return parsed_response.get('success')



