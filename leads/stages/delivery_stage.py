import datetime
import pytz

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

        buyer_contract = lead.offer.contract.parent
        mappings = buyer_contract.generate_delivery_form(lead.data)
        lead_data = mappings if mappings else lead.data
        deliveries = buyer_contract.attempt_delivery(lead_data)

        processed = []
        revenue_transaction = None
        for delivery in deliveries:
            transaction = DeliveryTransaction(type=TRANSACTION_DELIVERIES,
                                              lead=lead,
                                              status=TRANSACTION_STATUS_INITIALIZED,
                                              group_uuid=transaction_group_uuid)

            transaction.response = delivery.parsed_response
            transaction.request = delivery.request
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)

            if delivery.success:
                if buyer_contract.revenue_method == delivery.delivery:
                    lead.sold_at = datetime.datetime.now(tz=pytz.UTC)
                    revenue_transaction = transaction
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                processed.append(transaction)
            else:
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                processed.append(transaction)

        # TODO we will want to set a constraint so that a buyer contract must have a
        #  revenue method if it has deliveries - will allow us to eliminate this code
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