from contracts.preprocessors.base_preprocessor import BasePreprocessor
from contracts.constants import MOCK_PREPROCESSOR_RESPONSE


class MockPreprocessor(BasePreprocessor):
    def process(self, *args, **kwargs):
        return MOCK_PREPROCESSOR_RESPONSE
