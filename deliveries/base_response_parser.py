import json


class BaseResponseParser:
    class ParseError(Exception):
        pass

    def parse(self, response):
        raise NotImplementedError("The subclass must override this method.")

    @staticmethod
    def is_successful(parsed_response):
        raise NotImplementedError("The subclass must override this method.")

    @classmethod
    def label(cls):
        return cls.__name__

    @staticmethod
    def response_json(response):
        try:
            return response.json()
        except json.JSONDecodeError:
            return response.content
