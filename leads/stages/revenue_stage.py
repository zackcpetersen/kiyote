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
    @app.task(name="leads.stages.RevenueStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        # Must have successful deliveries for revenue
        if DeliveryTransaction.objects.filter(group_uuid=transaction_group_uuid,
                                              status=TRANSACTION_STATUS_SUCCESS).exists():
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
                return True, RevenueTransactionSerializer(transaction).data
            transaction.response = 'No Revenue Per Lead Set for {}'.format(
                lead.campaign.contract)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, RevenueTransactionSerializer(transaction).data
        contract = lead.offer.contract.parent if lead.offer else lead.api_contract
        return False, {'revenue': '{} must have at least one successful delivery to set revenue'.format(contract)}
