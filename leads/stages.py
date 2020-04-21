import datetime

import pytz

from rest_framework.response import Response

from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED
from leads.models import Lead, DuplicateTransaction, GeoTransaction, FormTransaction, \
    CapTransaction, SuppressionTransaction, DeliveryTransaction


class StageInterface:
    def __init__(self, lead):
        self.lead = Lead.objects.get(pk=lead)

    def process(self):
        raise NotImplementedError


class DuplicateStage(StageInterface):
    def __init__(self, lead):
        super(DuplicateStage, self).__init__(lead)
        self.transaction = DuplicateTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        # 60 days dupe check
        leads = Lead.objects.filter(
            offer__contract__in=buyer_contract.get_descendants(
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
            return Response(status=400)
        else:
            self.transaction.response = "Dupe check passed."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=200)


class GeoStage(StageInterface):
    def __index__(self, lead):
        super(GeoStage, self).__init__(lead)
        self.transaction = GeoTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        has_location, exceptions = buyer_contract.has_location(
            self.lead.data.get('postal_code'))
        if has_location:
            self.transaction.response = "Lead Offer Geo Check Passed."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=200)
        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return Response(status=400)


class FormStage(StageInterface):
    def __init__(self, lead):
        super(FormStage, self).__init__(lead)
        self.transaction = FormTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        is_valid, exceptions = buyer_contract.scrub_form_is_valid(
            self.lead.data, check_ancestors=True)
        if is_valid:
            self.transaction.response = "Form Valid."
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=200)

        else:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return Response(status=400)


class CapStage(StageInterface):
    def __init__(self, lead):
        super(CapStage, self).__init__(lead)
        self.transaction = CapTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        is_valid, exceptions = buyer_contract.is_capped(check_ancestors=True)
        if not is_valid:
            self.transaction.response = str(exceptions)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return Response(status=200)

        else:
            self.transaction.response = "Buyer Contract {} and ancestors are not Capped".format(
                buyer_contract.pk)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=400)


class SuppressionStage(StageInterface):
    def __init__(self, lead):
        super(SuppressionStage, self).__init__(lead)
        self.transaction = SuppressionTransaction(
            lead=self.lead, status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        partner_contract = self.lead.campaign.contract
        is_valid, exceptions = buyer_contract.is_suppressed(partner_contract, check_ancestors=True)
        if not is_valid:
            self.transaction.response = "Buyer Contract {} or ancestor is suppressed for {}".format(
                buyer_contract.pk, partner_contract.pk)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_FAILED
            self.transaction.save()
            return Response(status=200)

        else:
            self.transaction.response = "Buyer Contract {} and ancestors are not suppressed for {}".format(
                buyer_contract.pk, partner_contract.pk)
            print(self.transaction.response)
            self.transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            self.transaction.status = TRANSACTION_STATUS_SUCCESS
            self.transaction.save()
            return Response(status=400)


class DeliveryStage(StageInterface):
    def __init__(self, lead):
        super(DeliveryStage, self).__init__(lead)
        # self.transaction = DeliveryTransaction(lead=self.lead,
        #                                        status=TRANSACTION_STATUS_INITIALIZED)

    def process(self):
        buyer_contract = self.lead.offer.contract
        form = buyer_contract.generate_delivery_form(self.lead.data)
        deliveries = buyer_contract.attempt_delivery(
            form) if form else buyer_contract.attempt_delivery(self.lead.data)

        for delivery in deliveries:
            transaction = DeliveryTransaction(lead=self.lead,
                                              status=TRANSACTION_STATUS_INITIALIZED)

            transaction.response = delivery.parsed_response.get('data')
            transaction.request = delivery.request
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)

            if delivery.parsed_response.get('success'):
                print('Lead Delivered')
                transaction.status = TRANSACTION_STATUS_SUCCESS
                transaction.save()
                return Response(status=200)
            else:
                transaction.status = TRANSACTION_STATUS_FAILED
                transaction.save()
                return Response(status=400)

        if not deliveries:
            print('No Deliveries Found')


# Sister brand check

# Pre Processors

# Post Delivery
# set revenue

# Ping back
