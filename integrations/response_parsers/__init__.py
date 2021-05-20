import inspect

from deliveries.base_response_parser import BaseResponseParser
from integrations.response_parsers.leadhoop import *

API_RESPONSE_PARSERS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p is not BaseResponseParser and issubclass(
        p, BaseResponseParser)
]
API_RESPONSE_PARSERS.sort()
