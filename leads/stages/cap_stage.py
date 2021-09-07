import datetime
import pytz

from leads.api.serializers import CapTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, TRANSACTION_CAPS
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class CapStage(StageInterface):
    @staticmethod
    @app.task(name="CapStage")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = CapTransaction(
            type=TRANSACTION_CAPS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        buyer_contract = lead.offer.contract
        is_capped, exceptions = buyer_contract.is_capped(check_ancestors=True)
        if not is_capped:
            transaction.response = "Buyer Contract {} and ancestors are not Capped".format(
                buyer_contract.pk)
            print(transaction.response)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.save()
            return True, transaction
        else:
            transaction.response = str(exceptions)
            print(transaction.response)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.save()
            return False, CapTransactionSerializer(transaction).data
