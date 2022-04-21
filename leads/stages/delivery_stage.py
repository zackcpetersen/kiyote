import datetime
import pytz

from django.db.models import Q

from integrations.models import ApiIntegrationContract
from leads.api.serializers import DeliveryTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, TRANSACTION_STATUS_SKIPPED, \
    TRANSACTION_DELIVERIES
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class DeliveryStage(StageInterface):
    def __init__(self, lead_pk=None, transaction_group_uuid=None, *args, **kwargs):
        """
        The following code exists to create DeliveryTransactions with a status of
        `initialized` before being queued to celery.

        Celery then takes the transactions created here and continues
        the stage with them.
        """
        super(DeliveryStage, self).__init__(*args, **kwargs)
        if lead_pk and transaction_group_uuid:
            self.lead = Lead.objects.get(pk=lead_pk)
            self.transaction_group_uuid = transaction_group_uuid
            self.initialized_transactions = []
            self.transactions = []

            # Create Transactions for each Delivery
            contract = self.lead.get_revenue_method_contract()
            contract, class_name = contract.get_contract_type()

            ancestors_deliveries = contract.get_ancestors(ascending=True, include_self=True).filter(
                deliveries__isnull=False).values_list('deliveries__pk', flat=True)

            for delivery in ancestors_deliveries:
                successful_delivery = self.lead.successful_historic_delivery(
                    contract_class_name=class_name, ancestor_delivery=delivery)
                # If a previous transaction for this delivery was successful,
                # do not create a new DeliveryTransaction
                if not successful_delivery:
                    transaction = DeliveryTransaction(
                        type=TRANSACTION_DELIVERIES, lead=self.lead,
                        status=TRANSACTION_STATUS_INITIALIZED,
                        group_uuid=transaction_group_uuid)
                    if class_name == 'BuyerContract':
                        transaction.buyer_delivery = BuyerDelivery.objects.get(pk=delivery)
                    else:
                        # ApiIntegrationContract
                        transaction.integration_delivery = IntegrationDelivery.objects.get(pk=delivery)
                    transaction.save()
                    self.initialized_transactions.append(transaction)
                    self.transactions.append(transaction.id)

    @staticmethod
    @app.task(name="leads.stages.DeliveryStage.process")
    def process(lead_pk, transaction_group_uuid, transaction_ids=None):
        lead = Lead.objects.get(pk=lead_pk)
        contract = lead.get_revenue_method_contract()
        submitting_contract = contract if isinstance(contract, ApiIntegrationContract) else lead.offer.contract
        contract, class_name = contract.get_contract_type()
        delivery_transaction_pks = []
        revenue_transaction = None

        deliveries = lead.get_deliveries(submitting_contract=submitting_contract,
                                         delivery_contract=contract,
                                         lead=lead)
        for index, delivery in enumerate(deliveries):
            if transaction_ids:
                delivery_filter = Q(buyer_delivery=delivery.delivery) if class_name == 'BuyerContract' else Q(
                    integration_delivery=delivery.delivery)
                transaction = DeliveryTransaction.objects.get(delivery_filter, id__in=transaction_ids)
            else:
                transaction = DeliveryTransaction(
                    type=TRANSACTION_DELIVERIES, lead=lead,
                    status=TRANSACTION_STATUS_INITIALIZED,
                    group_uuid=transaction_group_uuid)
                if class_name == 'BuyerContract':
                    transaction.buyer_delivery = delivery.delivery
                else:
                    transaction.integration_delivery = delivery.delivery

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
                    reason_mappings = ReasonMapping.objects.all().order_by('-id')
                    for reason_mapping in reason_mappings:
                        reason, regex_match = reason_mapping.get_reason(transaction.response)
                        if reason:
                            lead.rejected_at = datetime.datetime.now(tz=pytz.UTC)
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
