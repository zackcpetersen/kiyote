from leads.models import Lead


class StageInterface:

    def process(self, *args):
        raise NotImplementedError
