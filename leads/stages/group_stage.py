import datetime
import pytz

from leads.api.serializers import BuyerGroupTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_BUYER_GROUP
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class BuyerGroupStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.GroupStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = BuyerGroupTransaction(type=TRANSACTION_BUYER_GROUP,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        buyer_contract = lead.offer.contract.parent
        buyer_group_dupe, buyer_group_exceptions = buyer_contract.check_leads_in_buyer_group(
            lead.lead_data.get('email'))
        if buyer_group_dupe:
            transaction.response = str(buyer_group_exceptions)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now()
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, BuyerGroupTransactionSerializer(transaction).data
        else:
            transaction.response = "BuyerGroup dupe not found for {}".format(lead.lead_data.get('email'))
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, BuyerGroupTransactionSerializer(transaction).data
