import datetime
import pytz

from leads.api.serializers import PingBackTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_PING_BACK
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class PingBackStage(StageInterface):
    def __init__(self, lead_pk, transaction_group_uuid, *args, **kwargs):
        """
        The following code exists to create PingBackTransactions with a status of
        `initialized` before being queued to celery.

        Celery then takes the transactions created here and continues
        the stage with them.
        """
        super(PingBackStage, self).__init__(*args, **kwargs)
        self.initialized_transactions = [PingBackTransaction.objects.create(
            type=TRANSACTION_PING_BACK,
            lead=Lead.objects.get(pk=lead_pk),
            status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)]
        self.transactions = self.initialized_transactions[0].id

    @staticmethod
    @app.task(name="leads.stages.PingBackStage.process")
    def process(lead_pk, transaction_group_uuid, transaction_ids=None):
        lead = Lead.objects.get(pk=lead_pk)
        partner_contract = lead.campaign.contract

        if transaction_ids:
            transaction = PingBackTransaction.objects.get(id=transaction_ids)
        else:
            transaction = PingBackTransaction(type=TRANSACTION_PING_BACK,
                                              lead=Lead.objects.get(pk=lead_pk),
                                              status=TRANSACTION_STATUS_INITIALIZED,
                                              group_uuid=transaction_group_uuid)

        # Must have successful deliveries for ping back
        if lead.transaction_set.filter(deliverytransaction__status=TRANSACTION_STATUS_SUCCESS).exists():
            try:
                ping_back, response = partner_contract.ping_back(lead)
            except Exception as e:
                transaction.ping_back_url = partner_contract.ping_back_url
                transaction.response = str(e)
                transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                return False, PingBackTransactionSerializer(transaction).data

            if ping_back:
                transaction.ping_back_url = partner_contract.ping_back_url
                transaction.response = str(response)
                transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                return True, PingBackTransactionSerializer(transaction).data
            else:
                transaction.response = "No ping back found in partner contracts."
                transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
                transaction.status = TRANSACTION_STATUS_SKIPPED
                transaction.save()
                return True, PingBackTransactionSerializer(transaction).data
        else:
            transaction.response = 'Must have at least one successful delivery to ping back'
            transaction.status = TRANSACTION_STATUS_SKIPPED
            transaction.save()
        return False, {
            'ping_back': '{} must have at least one successful delivery to ping back'.format(partner_contract)}
