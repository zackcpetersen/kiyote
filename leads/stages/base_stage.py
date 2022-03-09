class StageInterface:
    def __init__(self, *args, **kwargs):
        # This is for the async stages so on init they can have transactions created with a status
        # of initialized.
        pass

    def process(self, *args):
        raise NotImplementedError
