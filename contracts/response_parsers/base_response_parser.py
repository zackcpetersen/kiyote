import json
from xml.etree import ElementTree as ET


class BaseResponseParser:
    class ParseError(Exception):
        pass

    def parse(self, *args, **kwargs):
        raise NotImplementedError("The subclass must override this method and return a string.")

    @staticmethod
    def is_successful(parsed_response):
        raise NotImplementedError("The subclass must override this method and return a boolean.")

    @classmethod
    def label(cls):
        return cls.__name__

    @staticmethod
    def response_json(response):
        try:
            return response.json()
        except json.JSONDecodeError:
            return response.text

    @staticmethod
    def get_message(parsed_response):
        raise NotImplementedError("The subclass must override this method and return a string.")


class BaseXMLResponseParser(BaseResponseParser):
    def parse(self, response):
        """
        Returns a iterable that can be looped through or accessed via bracket notation `[1]`
        https://docs.python.org/3/library/xml.etree.elementtree.html#parsing-xml
        """
        try:
            return ET.fromstring(response.text)
        except ET.ParseError:
            raise self.ParseError('There was a problem parsing XML data. Response: {}'.format(response.text))
