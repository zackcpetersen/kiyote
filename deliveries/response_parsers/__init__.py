import inspect

from deliveries.response_parsers.proton import *
from deliveries.response_parsers.mock_response_parser import *

RESPONSE_PARSERS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p is not BaseResponseParser and issubclass(
        p, BaseResponseParser)
]
RESPONSE_PARSERS.sort()
