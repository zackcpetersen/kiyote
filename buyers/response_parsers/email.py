from contracts.response_parsers.base_response_parser import BaseResponseParser


class Email(BaseResponseParser):
    def parse(self, response):
        if isinstance(response, int):
            return response
        return str(response)

    @staticmethod
    def is_successful(parsed_response):
        return parsed_response == 1

    @staticmethod
    def has_exception(parsed_response):
        return None if parsed_response == 1 else parsed_response
