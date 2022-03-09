import inspect

from contracts.preprocessors.mock_preprocessor import *
from contracts.preprocessors.base_preprocessor import BasePreprocessor

CONTRACT_PREPROCESSORS = [
    (p.__name__, p.label()) for p in locals().values()
    if inspect.isclass(p) and p not in [BasePreprocessor, MockPreprocessor] and issubclass(
        p, BasePreprocessor)
]
CONTRACT_PREPROCESSORS.sort()
