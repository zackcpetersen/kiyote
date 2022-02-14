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
    @app.task(name="leads.stages.DeliveryStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        contract = lead.get_revenue_method_contract()
        contract, class_name = contract.get_contract_type()
        submitting_contract = contract if isinstance(contract, ApiIntegrationContract) else lead.offer.contract
        deliveries = lead.get_deliveries(submitting_contract=submitting_contract, delivery_contract=contract, lead=lead)
        delivery_transaction_pks = []
        revenue_transaction = None

        for delivery in deliveries:
            if class_name == 'BuyerContract':
                transaction = DeliveryTransaction.objects.create(
                    type=TRANSACTION_DELIVERIES, lead=lead,
                    status=TRANSACTION_STATUS_INITIALIZED,
                    group_uuid=transaction_group_uuid,
                    buyer_delivery=delivery.delivery)
            else:
                transaction = DeliveryTransaction.objects.create(
                    type=TRANSACTION_DELIVERIES, lead=lead,
                    status=TRANSACTION_STATUS_INITIALIZED,
                    group_uuid=transaction_group_uuid,
                    integration_delivery=delivery.delivery)

            transaction.response = delivery.parsed_response
            transaction.request = delivery.request
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.message = delivery.message

            if delivery.success:
                if contract.inherited_revenue_method == delivery.delivery:
                    lead.sold_at = datetime.datetime.now(tz=pytz.UTC)
                    lead.save()
                    revenue_transaction = transaction
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                delivery_transaction_pks.append(transaction.pk)
            else:
                if contract.inherited_revenue_method == delivery.delivery:
                    # TODO make sure this ordering starts at the last ReasonMapping
                    reason_mappings = ReasonMapping.objects.all().order_by('created_at')
                    for reason_mapping in reason_mappings:
                        reason, regex_match = reason_mapping.get_reason(transaction.response)
                        if reason:
                            lead.reason = reason
                            lead.save()
                            break
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                delivery_transaction_pks.append(transaction.pk)

        delivery_transactions = DeliveryTransaction.objects.filter(pk__in=delivery_transaction_pks)
        if delivery_transactions.exists():
            successful_deliveries = delivery_transactions.filter(status=TRANSACTION_STATUS_SUCCESS)
            successful_transaction = delivery_transactions.first()
            if revenue_transaction:
                successful_transaction = revenue_transaction
            elif successful_deliveries.exists():
                successful_transaction = successful_deliveries.first()
            success = True if successful_transaction.status == TRANSACTION_STATUS_SUCCESS else False
            return success, DeliveryTransactionSerializer(successful_transaction).data
        return False, {'deliveries': 'No deliveries found for this contract or it\'s ancestors'}
