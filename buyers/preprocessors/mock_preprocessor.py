from buyers.preprocessors.base_preprocessor import BasePreprocessor


class MockPreprocessor(BasePreprocessor):
    def process(self):
        return {"test": "data"}
