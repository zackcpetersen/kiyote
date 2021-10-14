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
    @app.task(name="leads.stages.ChannelStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = ChannelTransaction(
            type=TRANSACTION_CHANNELS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        contract = lead.offer.contract.parent if lead.offer else lead.api_contract
        partner_contract = lead.campaign.contract
        allowed, exceptions = contract.check_channels(partner_contract)
        if allowed:
            transaction.response = "Channels Allowed with {}, {}".format(
                contract, partner_contract)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, ChannelTransactionSerializer(transaction).data

        transaction.response = str(exceptions)
        print(transaction.response)
        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.status = TRANSACTION_STATUS_FAILED
        transaction.save()
        return False, ChannelTransactionSerializer(transaction).data
