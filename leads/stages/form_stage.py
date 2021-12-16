import datetime
import pytz

from leads.api.serializers import FormTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_FORMS
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class FormStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.FormStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = FormTransaction(
            type=TRANSACTION_FORMS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        offer_contract = lead.offer.contract
        lead_data = lead.data.get('submit_data') or lead.lead_data
        is_valid, exceptions = offer_contract.scrub_form_is_valid(
            lead_data, check_ancestors=True)
        if is_valid:
            transaction.response = "Form Valid."
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, FormTransactionSerializer(transaction).data
        else:
            transaction.response = str(exceptions)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, FormTransactionSerializer(transaction).data
