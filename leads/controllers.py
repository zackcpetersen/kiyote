import uuid

from leads.api.serializers import LeadDataSerializer
from leads import constants as lead_constants
from leads.models import Lead, LeadRequest
from neutron.celery import app

# LEAVE IMPORTED STAGES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.models import LeadCurrentIntegrationSearch
from leads.stages import *


class LeadStageController:
    def __init__(self, lead, stages):
        self.lead = lead
        self.stages = stages
        self.transaction_group_uuid = str(uuid.uuid4())

    def execute_stages(self, task=False):
        for stage_name, stage_description, stage_class_name in self.stages:
            stage = eval(stage_class_name)
            print(stage)
            success, transaction = stage.process(self.lead.pk, self.transaction_group_uuid)
            if success:
                continue
            else:
                for stage_name, stage_description, stage_class_name in self.stages:
                    stage = eval(stage_class_name).process(self.lead.pk, self.transaction_group_uuid)
        # TODO return if lead was successful or not

    def execute_stage(self, lead, stage, task=False):
        success, transaction = stage.process(self.lead.pk, self.transaction_group_uuid)


class LeadCreationController:
    def __init__(self, parent_search, form, request):
        self.parent_search = parent_search
        self.form = form
        self.form_data = self.form.cleaned_data
        self.request = request
        self.external_search = self.form.cleaned_data.get('external_search')
        lead_serializer = LeadDataSerializer(self.form.cleaned_data)

        self.lead = Lead.objects.create(
            campaign=parent_search.campaign,
            data=lead_serializer.data)
        self.create_lead_request()

        if self.external_search:
            self.stage_order = lead_constants.INTEGRATION_STAGE_ORDER
            self.lead.api_contract = self.external_search.integration.contract
            lead_data = form.cleaned_data.get('external_search').offer_hashes.get(
                form.cleaned_data['offer_hash'])
            lead_data.update(form.data.dict())
            self.remove_internal_fields(lead_data, form)
            lead_data = self.external_search.integration.integration_type.prepare_delivery(
                self.lead, lead_data, self.external_search)
        else:
            self.stage_order = lead_constants.INTERNAL_STAGE_ORDER
            self.lead.offer = self.form.cleaned_data['offer']
            lead_data = {**form.data.dict(), **form.cleaned_data}
            # TODO MAYBE - self.remove_internal_fields(lead_data, form)
        self.lead.data['submit_data'] = lead_data
        self.lead.save()

        self.stage_status = {'lead_id': self.lead.pk,
                             'successful': False}

    @staticmethod
    def remove_internal_fields(lead_data, form):
        [lead_data.pop(key) for key in form.cleaned_data.keys() if key in lead_data]

    def create_lead_request(self):
        return LeadRequest.objects.create(
            lead=self.lead,
            headers=dict(self.request.headers),
            data=self.request.data)
