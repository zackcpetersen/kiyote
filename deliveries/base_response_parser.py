class BaseResponseParser:
    class ParseError(Exception):
        pass

    def parse(self, response):
        raise NotImplementedError("The subclass must override this method.")

    @classmethod
    def label(cls):
        return cls.__name__
