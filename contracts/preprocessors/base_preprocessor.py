class BasePreprocessor:
    def process(self, *args, **kwargs):
        raise NotImplementedError('This method needs to be implemented')

    def preprocess_headers(self, *args, **kwargs):
        return

    @classmethod
    def label(cls):
        return cls.__name__
