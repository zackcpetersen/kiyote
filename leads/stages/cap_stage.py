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
    @app.task(name="leads.stages.CapStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = CapTransaction(
            type=TRANSACTION_CAPS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        partner_contract = lead.campaign.contract
        partner_capped, exceptions = partner_contract.is_capped()
        if not partner_capped:
            contract = lead.offer.contract if lead.offer else lead.api_contract
            is_capped, exceptions = contract.is_capped()
            if not is_capped:
                transaction.response = "{} {} and ancestors are not Capped".format(
                    contract.__class__.__name__, contract.pk)
                transaction.status = TRANSACTION_STATUS_SUCCESS
            else:
                transaction.response = str(exceptions)
                transaction.status = TRANSACTION_STATUS_FAILED
        else:
            transaction.response = str(exceptions)
            transaction.status = TRANSACTION_STATUS_FAILED

        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.save()
        success = bool(transaction.status == TRANSACTION_STATUS_SUCCESS)
        return success, CapTransactionSerializer(transaction).data
