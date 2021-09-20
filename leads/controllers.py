import uuid

from django.http import QueryDict

from leads.api.serializers import LeadDataSerializer
from leads import constants as lead_constants
from leads.models import Lead, LeadRequest

# LEAVE IMPORTED STAGES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.models import LeadCurrentIntegrationSearch
from leads.stages import *


class LeadStageController:
    def __init__(self, lead, stages, async_stages):
        self.lead = lead
        self.stages = stages
        self.async_stages = async_stages
        self.transaction_group_uuid = str(uuid.uuid4())

    def execute_stages(self):
        successful = []
        failed_transactions = []

        if self.stages:
            # for order, stage_name, stage_description, stage_class_name in self.stages:
            for order, stage_name, stage_description, stage_class_name in self.async_stages:
                stage = eval(stage_class_name)
                success, transaction = stage.process(self.lead.pk, self.transaction_group_uuid)
                successful.append(success)
                if not success:
                    failed_transactions.append(transaction)

        if (all(successful) or successful == []) and self.async_stages:
            for order, stage_name, stage_description, stage_class_name in self.async_stages:
                stage = eval(stage_class_name)
                stage.process.delay(self.lead.pk, self.transaction_group_uuid)

        return all(successful), failed_transactions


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
            self.lead_data = form.data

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
            form_data = form.data.dict() if isinstance(form.data, QueryDict) else form.data
            lead_data = {**form_data, **form.custom_clean()}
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
