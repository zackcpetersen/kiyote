import uuid

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.stages import *
from neutron.celery import celery_app


class LeadSubmissionController:
    def __init__(self, lead, stages):
        self.lead = lead
        self.stages = stages
        self.transaction_group_uuid = str(uuid.uuid4())

    def execute_stages(self, task=False):
        for stage_name, stage_description, stage_class_name in self.stages:
            stage = eval(stage_class_name)(self.lead.pk, self.transaction_group_uuid)
            success, transaction = stage.process()
            if success:
                continue
            else:
                for stage_name, stage_description, stage_class_name in self.stages:
                    stage = eval(stage_class_name)(self.lead.pk, self.transaction_group_uuid)
                    success, transaction = stage.delay().process()
                return success, transaction
