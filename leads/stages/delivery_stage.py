import datetime
import pytz

from integrations.models import ApiIntegrationContract
from leads.api.serializers import DeliveryTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, TRANSACTION_STATUS_SKIPPED, \
    TRANSACTION_DELIVERIES
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class DeliveryStage(StageInterface):
    @staticmethod
    @app.task(name="DeliveryStage")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        contract = lead.get_revenue_method_contract()
        submitting_contract = contract if isinstance(contract, ApiIntegrationContract) else lead.offer.contract
        deliveries = lead.get_deliveries(submitting_contract=submitting_contract, delivery_contract=contract, lead=lead)
        processed = []
        revenue_transaction = None
        for delivery in deliveries:
            transaction = DeliveryTransaction.objects.create(
                type=TRANSACTION_DELIVERIES, lead=lead,
                status=TRANSACTION_STATUS_INITIALIZED,
                group_uuid=transaction_group_uuid,
                delivery=delivery.delivery)

            transaction.response = delivery.parsed_response
            transaction.request = delivery.request
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.message = delivery.message

            if delivery.success:
                if contract.revenue_method == delivery.delivery:
                    lead.sold_at = datetime.datetime.now(tz=pytz.UTC)
                    lead.save()
                    revenue_transaction = transaction
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                processed.append(transaction)
            else:
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                processed.append(transaction)

        # TODO update buyer contract revenue method to first found delivery if rev method doesn't exist
        #  should be able to remove this code after
        if processed:
            successful_transaction = processed[0]
            for transaction in processed:
                if transaction == revenue_transaction:
                    successful_transaction = transaction
                    break
                if transaction.status == TRANSACTION_STATUS_SUCCESS:
                    successful_transaction = transaction
            success = True if successful_transaction.status == \
                              TRANSACTION_STATUS_SUCCESS else False
            return success, successful_transaction
        else:
            return False, None
