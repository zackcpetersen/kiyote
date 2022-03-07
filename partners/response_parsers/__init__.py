import inspect

from contracts.response_parsers.base_response_parser import BaseResponseParser, BaseXMLResponseParser
from partners.response_parsers.test_mock_response_parser import *

PARTNER_RESPONSE_PARSERS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p not in [BaseResponseParser,
                                        BaseXMLResponseParser,
                                        TestMockResponseParser] and issubclass(p, BaseResponseParser)
]
PARTNER_RESPONSE_PARSERS.sort()
