from contracts.preprocessors.base_preprocessor import BasePreprocessor


class EmailPreprocessor(BasePreprocessor):
    def process(self, *args, **kwargs):
        return kwargs.get('lead_data').get('submit_data')
