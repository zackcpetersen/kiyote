import datetime

from leads.api.serializers import PingBackTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_PING_BACK
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class PingBackStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.PingBackStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        partner_contract = lead.campaign.contract

        # Must have successful deliveries for ping back
        if DeliveryTransaction.objects.filter(group_uuid=transaction_group_uuid,
                                              status=TRANSACTION_STATUS_SUCCESS).exists():
            transaction = PingBackTransaction(type=TRANSACTION_PING_BACK,
                                              lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
                                              group_uuid=transaction_group_uuid)
            try:
                ping_back, response = partner_contract.ping_back(lead)
            except Exception as e:
                transaction.response = str(e)
                print(transaction.response)
                transaction.completed_at = datetime.datetime.now()
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                return False, PingBackTransactionSerializer(transaction).data

            if ping_back:
                transaction.response = str(response)
                print(transaction.response)
                transaction.completed_at = datetime.datetime.now()
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                return True, PingBackTransactionSerializer(transaction).data
            else:
                transaction.response = "No ping back found in partner contracts."
                print(transaction.response)
                transaction.completed_at = datetime.datetime.now()
                transaction.status = TRANSACTION_STATUS_SKIPPED
                transaction.save()
                return True, PingBackTransactionSerializer(transaction).data
        return False, {
            'ping_back': '{} must have at least one successful delivery to ping back'.format(partner_contract)}
