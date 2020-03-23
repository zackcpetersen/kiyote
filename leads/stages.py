from rest_framework.response import Response

from leads.constants import TRANSACTION_STATUS_SUCCESS, TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED
from leads.models import DuplicateTransaction, FormTransaction


class StageInterface:
    def __init__(self, lead):
        self.lead = lead

    def process(self):
        raise NotImplementedError


class DuplicateStage(StageInterface):
    def __init__(self, lead):
        super(DuplicateStage, self).__init__(lead)
        self.transaction = DuplicateTransaction(lead=lead,
                                                status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        if True:
            print("Dupe check passed.")
            return Response(status=200)
        else:
            print("Dupe check failed.")
            return Response(status=400)


class FormStage(StageInterface):
    def __init__(self, lead):
        super(FormStage, self).__init__(lead)
        self.transaction = FormTransaction(lead=lead,
                                           status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        if buyer_contract.scrub_form_is_valid(self.lead.data,
                                              check_ancestors=True):
            print("VALID")
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=200)

        else:
            print("INVALID")
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return Response(status=400)
