import datetime
import pytz

from leads.api.serializers import RevenueTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_REVENUE
from leads.stages.base_stage import StageInterface
from leads.models import *
from kiyote.celery import app


class RevenueStage(StageInterface):  # TODO we want to rename this stage
    def __init__(self, lead_pk, transaction_group_uuid, *args, **kwargs):
        """
        The following code exists to create RevenueTransactions with a status of
        `initialized` before being queued to celery.

        Celery then takes the transactions created here and continues
        the stage with them.
        """
        super(RevenueStage, self).__init__(*args, **kwargs)
        self.initialized_transactions = [RevenueTransaction.objects.create(
            type=TRANSACTION_REVENUE,
            lead=Lead.objects.get(pk=lead_pk),
            status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)]
        self.transactions = self.initialized_transactions[0].id

    @staticmethod
    @app.task(name="leads.stages.RevenueStage.process")
    def process(lead_pk, transaction_group_uuid, transaction_ids=None):
        lead = Lead.objects.get(pk=lead_pk)

        if transaction_ids:
            transaction = RevenueTransaction.objects.get(id=transaction_ids)
        else:
            transaction = RevenueTransaction(type=TRANSACTION_REVENUE,
                                             lead=Lead.objects.get(pk=lead_pk),
                                             status=TRANSACTION_STATUS_INITIALIZED,
                                             group_uuid=transaction_group_uuid)
        # Must have successful deliveries for revenue
        if lead.transaction_set.filter(deliverytransaction__status=TRANSACTION_STATUS_SUCCESS).exists():
            if lead.sold_at:
                revenue = lead.get_revenue()
                lead.revenue = revenue
                lead.calculate_rev_margin_payout()
            if lead.revenue < lead.payout:
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.response = 'Lead has a negative margin, Revenue: {} Payout: {} Margin: {}'.format(
                    lead.revenue, lead.payout, lead.margin)
                transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
                transaction.save()
                return False, RevenueTransactionSerializer(transaction).data
            elif lead.revenue:
                transaction.response = 'Revenue: {} Payout: {} Margin: {}'.format(
                    lead.revenue, lead.payout, lead.margin)
                transaction.revenue = lead.revenue
                transaction.margin = lead.margin
                transaction.payout = lead.payout
                transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                return True, RevenueTransactionSerializer(transaction).data
            transaction.response = 'No Revenue Per Lead Set for {}'.format(
                lead.campaign.contract)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, RevenueTransactionSerializer(transaction).data
        else:
            transaction.response = 'Must have at least one successful delivery to run revenue stage'
            transaction.status = TRANSACTION_STATUS_SKIPPED
            transaction.save()
        contract = lead.offer.contract.parent if lead.offer else lead.api_contract
        return False, {'revenue': '{} must have at least one successful delivery to set revenue'.format(contract)}
