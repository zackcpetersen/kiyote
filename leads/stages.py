import datetime

import pytz

from rest_framework.response import Response
from neutron.celery import app

from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, TRANSACTION_STATUS_SKIPPED
from leads.models import *


class StageInterface:
    def __init__(self, lead):
        self.lead = Lead.objects.get(pk=lead)

    def process(self):
        raise NotImplementedError


class TestEmailStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(TestEmailStage, self).__init__(lead)
        self.transaction = TestEmailTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        email = self.lead.data.get('email')
        is_test, exceptions = self.lead.check_test_email()

        if is_test:
            self.transaction.response = str(exceptions)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction

        self.transaction.response = "Lead with email: {} is not test".format(email)
        self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        self.transaction.status = TRANSACTION_STATUS_SUCCESS
        self.transaction.save()
        return True, self.transaction


class ChannelStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(ChannelStage, self).__init__(lead)
        self.transaction = ChannelTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        buyer_contract = self.lead.offer.contract.parent
        partner_contract = self.lead.campaign.contract
        allowed, exceptions = buyer_contract.check_channels(partner_contract)

        if allowed:
            self.transaction.response = "Channels Allowed with {}, {}".format(
                buyer_contract, partner_contract)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction

        self.transaction.response = str(exceptions)
        print(self.transaction.response)
        self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        self.transaction.status = TRANSACTION_STATUS_FAILED
        self.transaction.save()
        return False, self.transaction


class DuplicateStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(DuplicateStage, self).__init__(lead)
        self.transaction = DuplicateTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        offer_contract = self.lead.offer.contract
        buyer_contract = offer_contract.parent
        # 60 days dupe check
        leads = Lead.objects.filter(
            offer__contract__parent__in=buyer_contract.get_descendants(
                include_self=True),
            data=self.lead.data
        ).exclude(pk=self.lead.pk)

        if leads:
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.response = "Dupe check failed for leads {}".format(
                leads)
            print(self.transaction.response)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction
        else:
            self.transaction.response = "Dupe check passed."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction


class GeoStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(GeoStage, self).__init__(lead)
        self.transaction = GeoTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        offer_contract = self.lead.offer.contract
        has_location, exceptions = offer_contract.has_location(
            self.lead.data.get('postal_code'), check_ancestors=True,
            lead_stage=True)
        if has_location:
            self.transaction.response = "Lead Offer Geo Check Passed."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction
        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction


class FormStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(FormStage, self).__init__(lead)
        self.transaction = FormTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        offer_contract = self.lead.offer.contract
        is_valid, exceptions = offer_contract.scrub_form_is_valid(
            self.lead.data, check_ancestors=True)
        if is_valid:
            self.transaction.response = "Form Valid."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction
        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction


class CapStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(CapStage, self).__init__(lead)
        self.transaction = CapTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        offer_contract = self.lead.offer.contract
        is_capped, exceptions = offer_contract.is_capped(check_ancestors=True,
                                                         lead_stage=True)
        if not is_capped:
            self.transaction.response = "Offer Contract {} and ancestors are not Capped".format(
                offer_contract.pk)
            print(self.transaction.response)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.save()
            return True, self.transaction
        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.save()
            return False, self.transaction


class SuppressionStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(SuppressionStage, self).__init__(lead)
        self.transaction = SuppressionTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        offer_contract = self.lead.offer.contract
        partner_contract = self.lead.campaign.contract
        is_suppressed, exceptions = offer_contract.is_suppressed(
            partner_contract, check_ancestors=True, lead_stage=True)
        if not is_suppressed:
            self.transaction.response = "Offer Contract {} or ancestor is " \
                                        "not suppressed for {}".format(
                                            offer_contract.pk,
                                            partner_contract.pk)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction
        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction


# Sister brand check
class BuyerGroupStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(BuyerGroupStage, self).__init__(lead)
        self.transaction = BuyerGroupTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        buyer_contract = self.lead.offer.contract.parent
        buyer_group_dupe, buyer_group_exceptions = buyer_contract.check_leads_in_buyer_group(
            self.lead.data.get('email'))
        if buyer_group_dupe:
            self.transaction.response = str(buyer_group_exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now()
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction
        else:
            self.transaction.response = "BuyerGroup dupe not found for {}".format(self.lead.data.get('email'))
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction


class DeliveryStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(DeliveryStage, self).__init__(lead)
        self.group_uuid = transaction_group_uuid

    def process(self):
        buyer_contract = self.lead.offer.contract.parent
        mappings = buyer_contract.generate_delivery_form(self.lead.data)
        lead_data = mappings if mappings else self.lead.data
        deliveries = buyer_contract.attempt_delivery(lead_data)

        processed = []
        revenue_transaction = None
        for delivery in deliveries:
            transaction = DeliveryTransaction(lead=self.lead,
                                              status=TRANSACTION_STATUS_INITIALIZED,
                                              group_uuid=self.group_uuid)

            transaction.response = delivery.parsed_response
            transaction.request = delivery.request
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)

            if delivery.success:
                if buyer_contract.revenue_method == delivery.delivery:
                    self.lead.sold_at = datetime.datetime.now(tz=pytz.UTC)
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


class PingBackStage(StageInterface):
    def __init__(self, lead, transaction_group_uuid):
        super(PingBackStage, self).__init__(lead)
        self.transaction = PingBackTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

    def process(self):
        partner_contract = self.lead.campaign.contract

        try:
            ping_back, response = partner_contract.ping_back(self.lead)
        except Exception as e:
            self.transaction.response = str(e)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now()
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return False, self.transaction

        if ping_back:
            self.transaction.response = str(response)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now()
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction
        else:
            self.transaction.response = "No ping back found in partner contracts."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now()
            self.transaction.status = TRANSACTION_STATUS_SKIPPED
            self.transaction.save()
            return True, self.transaction


class RevenueStage(StageInterface):  # TODO we want to rename this stage
    def __init__(self, lead, transaction_group_uuid):
        super(RevenueStage, self).__init__(lead)
        self.transaction = RevenueTransaction(lead=self.lead,
                                              status=TRANSACTION_STATUS_INITIALIZED,
                                              group_uuid=transaction_group_uuid)

    def process(self):
        if self.lead.sold_at:
            self.lead.calculate_rev_margin_payout()
        if self.lead.revenue:
            self.transaction.response = 'Revenue: {} Payout: {} Margin: {}'.format(
                self.lead.revenue, self.lead.payout, self.lead.margin)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return True, self.transaction
        self.transaction.response = 'No Revenue Per Lead Set for {}'.format(
            self.lead.campaign.contract)
        self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        self.transaction.status = TRANSACTION_STATUS_FAILED
        self.transaction.save()
        return False, self.transaction


# Post Delivery
# set revenue
