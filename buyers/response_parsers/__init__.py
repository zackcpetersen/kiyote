import inspect

from contracts.response_parsers.mock_response_parser import *
from buyers.response_parsers.proton import *
from buyers.response_parsers.sparkroom import *
from buyers.response_parsers.email import *
from buyers.response_parsers.zapier import *
from contracts.response_parsers.base_response_parser import BaseResponseParser, BaseXMLResponseParser

BUYER_RESPONSE_PARSERS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p not in [BaseResponseParser,
                                        MockResponseParser,
                                        MockResponseTestingParser,
                                        BaseXMLResponseParser] and issubclass(p, BaseResponseParser)
]
BUYER_RESPONSE_PARSERS.sort()
