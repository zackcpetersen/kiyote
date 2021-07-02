import uuid

from leads.api.serializers import LeadDataSerializer
from leads import constants as lead_constants
from leads.models import Lead, LeadRequest
from neutron.celery import app

# LEAVE IMPORTED STAGES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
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

    def execute_stage(self, lead, stage, task=False):
        success, transaction = stage.process(self.lead.pk, self.transaction_group_uuid)

# API Submit Case.  Syncrenously processes all stages other than delivery, post delivery, and ping back
    # If a pre delivery stage fails run all other pre delivery stages as group.
    # If all stages are successful run delivery, post delivery, and ping back as chain
# Pre Delivery Stage Restart.  Rerun Stage as chord and check if delivery stages should run with callback
# Delivery Stage Restart, Re Run delivery, post delivery, and ping back as chain.
