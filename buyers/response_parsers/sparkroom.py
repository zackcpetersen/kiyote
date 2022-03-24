from buyers import constants as buyer_constants
from contracts.response_parsers.base_response_parser import BaseXMLResponseParser


class Sparkroom(BaseXMLResponseParser):
    def parse(self, response):
        element = super(Sparkroom, self).parse(response)
        return {child.tag: child.text for child in element}

    def is_successful(self, parsed):
        return parsed.get('RESULT') == buyer_constants.SPARKROOM_SUCCESS_VALUE

    @staticmethod
    def get_message(parsed_response):
        return parsed_response.get('MESSAGE')
