from buyers.preprocessors.base_preprocessor import BasePreprocessor
from buyers.constants import MOCK_PREPROCESSOR_RESPONSE


class MockPreprocessor(BasePreprocessor):
    def process(self, *args, **kwargs):
        return MOCK_PREPROCESSOR_RESPONSE
