import inspect

from buyers.response_parsers.mock_response_parser import *
from buyers.response_parsers.proton import *
from buyers.response_parsers.sparkroom import *
from deliveries.base_response_parser import BaseResponseParser

BUYER_RESPONSE_PARSERS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p is not BaseResponseParser and issubclass(
        p, BaseResponseParser)
]
BUYER_RESPONSE_PARSERS.sort()
