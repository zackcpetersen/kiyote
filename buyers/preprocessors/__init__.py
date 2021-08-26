import inspect

from buyers.preprocessors.mock_preprocessor import *
from buyers.preprocessors.base_preprocessor import BasePreprocessor

BUYER_PREPROCESSORS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p not in [BasePreprocessor, MockPreprocessor] and issubclass(
        p, BasePreprocessor)
]
BUYER_PREPROCESSORS.sort()
