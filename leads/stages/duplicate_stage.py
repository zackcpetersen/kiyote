import datetime
import pytz

from django.db.models import F

from leads.api.serializers import DuplicateTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_DUPES
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class DuplicateStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.DuplicateStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = DuplicateTransaction(type=TRANSACTION_DUPES,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        buyer_contract = lead.offer.contract
        # 60 days dupe check
        leads = Lead.objects.filter(
            offer__contract__in=buyer_contract.get_descendants(
                include_self=True),
            data__lead_data=lead.lead_data
        ).exclude(pk=lead.pk)

        if leads:
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            lead_values = leads.values('id', email=F('data__lead_data__email'))
            transaction.response = "Duplicate lead check failed for leads {}".format(list(lead_values))
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, DuplicateTransactionSerializer(transaction).data
        else:
            transaction.response = "Dupe check passed."
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, DuplicateTransactionSerializer(transaction).data
