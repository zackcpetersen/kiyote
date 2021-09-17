import datetime
import pytz

from leads.api.serializers import GeoTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_GEOS
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class GeoStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.GeoStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = GeoTransaction(type=TRANSACTION_GEOS,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        buyer_contract = lead.offer.contract
        has_location, exceptions = buyer_contract.has_location(
            lead.lead_data.get('postal_code'))
        if has_location:
            transaction.response = "Lead Offer Geo Check Passed."
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, GeoTransactionSerializer(transaction).data
        else:
            transaction.response = str(exceptions)
            print(transaction.response)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, GeoTransactionSerializer(transaction).data
