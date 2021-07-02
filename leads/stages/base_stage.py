from leads.models import Lead


class StageInterface:
    def __init__(self, lead):
        self.lead = Lead.objects.get(pk=lead)

    def process(self):
        raise NotImplementedError
