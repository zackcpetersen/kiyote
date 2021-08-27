import datetime
import pytz

from leads.api.serializers import ChannelTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED,\
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_CHANNELS
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class ChannelStage(StageInterface):
    @staticmethod
    @app.task(name="ChannelStage")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = ChannelTransaction(
            type=TRANSACTION_CHANNELS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        buyer_contract = lead.offer.contract.parent
        partner_contract = lead.campaign.contract
        allowed, exceptions = buyer_contract.check_channels(partner_contract)
        allowed = True #Remove
        if allowed:
            transaction.response = "Channels Allowed with {}, {}".format(
                buyer_contract, partner_contract)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, transaction

        transaction.response = str(exceptions)
        print(transaction.response)
        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.status = TRANSACTION_STATUS_FAILED
        transaction.save()
        return False, ChannelTransactionSerializer(transaction).data
