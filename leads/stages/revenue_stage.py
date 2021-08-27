import datetime
import pytz

from leads.api.serializers import RevenueTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_REVENUE
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class RevenueStage(StageInterface):  # TODO we want to rename this stage
    @staticmethod
    @app.task(name="RevenueStage")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)

        transaction = RevenueTransaction(type=TRANSACTION_REVENUE,
                                         lead=lead,
                                         status=TRANSACTION_STATUS_INITIALIZED,
                                         group_uuid=transaction_group_uuid)

        if lead.sold_at:
            lead.calculate_rev_margin_payout()
        if lead.revenue:
            transaction.response = 'Revenue: {} Payout: {} Margin: {}'.format(
                lead.revenue, lead.payout, lead.margin)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_SUCCESS
            transaction.save()
            return True, transaction
        transaction.response = 'No Revenue Per Lead Set for {}'.format(
            lead.campaign.contract)
        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.status = TRANSACTION_STATUS_FAILED
        transaction.save()
        return False, RevenueTransactionSerializer(transaction).data
