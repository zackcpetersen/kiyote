import datetime
import pytz

from leads.api.serializers import SuppressionTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_SUPPRESSIONS
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class SuppressionStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.SuppressionStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = SuppressionTransaction(
            type=TRANSACTION_SUPPRESSIONS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        contract = lead.offer.contract if lead.offer else lead.api_contract
        partner_contract = lead.campaign.contract
        is_suppressed, exceptions = contract.is_suppressed(partner_contract, check_ancestors=True)
        if not is_suppressed:
            transaction.response = "{} {} or ancestor is not suppressed for {}".format(
                contract.__class__.__name__, contract.pk, partner_contract.pk)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, SuppressionTransactionSerializer(transaction).data
        else:
            transaction.response = str(exceptions)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, SuppressionTransactionSerializer(transaction).data
