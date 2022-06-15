import uuid

from celery import chain

from leads.api.serializers import LeadDataSerializer, TransactionRelatedField
from leads import constants as lead_constants
from leads.models import Lead, LeadRequest, Transaction, Reason

# LEAVE IMPORTED STAGES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.models import LeadCurrentIntegrationSearch
from leads.stages import *


class LeadStageController:
    def __init__(self, lead, stages, async_stages):
        self.lead = lead
        self.stages = stages
        self.async_stages = async_stages
        self.transaction_group_uuid = str(uuid.uuid4())
        self.successful_transactions = []
        self.failed_transactions = []
        self.transaction_objects = []

    def execute_stages(self):
        if self.stages:
            self.execute_synchronous_stages()
            if self.failed_transactions:
                self.lead.reason, created = Reason.objects.get_or_create(
                    name='Internal Scrub',
                    description='One or more internal stages failed.',
                )
                self.lead.save()

        if (all(self.successful_transactions) or self.successful_transactions == []) and self.async_stages:
            self.execute_async_stages()

        return all(self.successful_transactions), self.failed_transactions

    def execute_synchronous_stages(self):
        for order, stage_name, stage_description, stage_class_name in self.stages:
            stage = eval(stage_class_name)
            success, transaction = stage.process(self.lead.pk, self.transaction_group_uuid)
            self.transaction_objects.append(transaction)
            self.successful_transactions.append(success)
            if not success:
                self.failed_transactions.append(transaction)

    def execute_async_stages(self):
        """
        Can ignore warning below `Expected type 'Signature', got 'list' instead`
        that IDE raises here - a list instead of a Signature is the only way I
        know of to do this based on variable async_stages

        This chains each async stage in celery so that they run in
        order and one only runs after the previous was successful

        To debug through stage code, use 'execute_synchronous_stages'
        and pass stages you'd like to debug through to self.stages
        https://docs.celeryproject.org/en/stable/userguide/canvas.html#chains
        """
        initialized_stages = [eval(stage[3])(lead_pk=self.lead.pk, transaction_group_uuid=self.transaction_group_uuid)
                              for stage in self.async_stages]

        # adding serialized transaction data in response for initialized transactions above
        self.transaction_objects.extend(
            [TransactionRelatedField(transaction).data for stage in
             initialized_stages for transaction in stage.initialized_transactions])

        chain([stage.process.si(
            lead_pk=self.lead.pk,
            transaction_group_uuid=self.transaction_group_uuid,
            transaction_ids=stage.transactions
        ) for stage in initialized_stages]).apply_async()


class LeadCreationController:
    def __init__(self, form, request, parent_search=None, campaign=None):
        """
        Pass parent_search from SubmissionView, or campaign from DirectSubmissionView
        """
        if not (parent_search or campaign) or (parent_search and campaign):
            raise Exception('You must pass EITHER parent search or campaign!')
        self.form_data = form.cleaned_data
        self.external_search = self.form_data.get('external_search')
        if parent_search:
            self.parent_search = parent_search
            self.campaign = self.parent_search.campaign
            self.lead_data = self.parent_search.search_params
        if campaign:
            self.campaign = campaign
            self.lead_data = form.custom_clean()

        self.request = request
        lead_serializer = LeadDataSerializer({**self.form_data, 'lead_data': self.lead_data})

        self.lead = Lead.objects.create(
            campaign=self.campaign,
            data=lead_serializer.data)
        self.create_lead_request()

        if self.external_search:
            # Submitting to ApiContract
            self.synchronous_stage_order = lead_constants.INTEGRATION_SYNCHRONOUS_ORDER
            self.async_stage_order = lead_constants.INTEGRATION_ASYNCHRONOUS_ORDER
            self.lead.api_contract = self.external_search.integration.contract
            lead_data = form.cleaned_data.get('external_search').offer_hashes.get(
                form.cleaned_data['offer_hash'])
            lead_data.update(form.data.dict())
            self.remove_internal_fields(lead_data, form)
            lead_data = self.external_search.integration.integration_type.prepare_delivery(
                self.lead, lead_data, self.external_search)
        else:
            # Submitting to internal offer
            self.synchronous_stage_order = lead_constants.INTERNAL_SYNCHRONOUS_ORDER
            self.async_stage_order = lead_constants.INTERNAL_ASYNCHRONOUS_ORDER
            self.lead.offer = self.form_data['offer']
            lead_data = {**form.data, **form.custom_clean()}
        self.lead.data['submit_data'] = lead_data
        self.lead.save()

        self.stage_status = {'lead_id': self.lead.pk,
                             'successful': False,
                             'transactions': []}

    @staticmethod
    def remove_internal_fields(lead_data, form):
        [lead_data.pop(key) for key in form.cleaned_data.keys() if key in lead_data]

    def create_lead_request(self):
        return LeadRequest.objects.create(
            lead=self.lead,
            headers=dict(self.request.headers),
            data=self.request.data)
