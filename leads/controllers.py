import re
import uuid

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.models import Reason, TransactionReasonMapping
from leads.stages import *
from neutron.celery import celery_app


class LeadStageController:
    def __init__(self, lead, stages):
        self.lead = lead
        self.stages = stages
        self.transaction_group_uuid = str(uuid.uuid4())

    def execute_stages(self, task=False):
        for stage_name, stage_description, stage_class_name in self.stages:
            stage = eval(stage_class_name)(self.lead.pk, self.transaction_group_uuid)
            print(stage)
            success, transaction = stage.process()
            if success:
                continue
            else:
                for stage_name, stage_description, stage_class_name in self.stages:
                    stage = eval(stage_class_name)(self.lead.pk, self.transaction_group_uuid)
                    stage.process().delay()

# API Submit Case.  Syncrenously processes all stages other than delivery, post delivery, and ping back
    # If a pre delivery stage fails run all other pre delivery stages as group.
    # If all stages are successful run delivery, post delivery, and ping back as chain
# Pre Delivery Stage Restart.  Rerun Stage as chord and check if delivery stages should run with callback
# Delivery Stage Restart, Re Run delivery, post delivery, and ping back as chain.


class ReasonController:
    @staticmethod
    def get_reason(reason, delivery):
        reason_mappings = TransactionReasonMapping.objects.filter(delivery=delivery)
        for mapping in reason_mappings:
            match = re.search(mapping.regex.regex_value, reason)
            if match:
                return mapping.reason, match.groups()
            return None, ()
        return None, ()

    @staticmethod
    def get_or_create_reason_mapping(reason, delivery, regex):
        mapping = TransactionReasonMapping.objects.get(reason=reason, delivery=delivery)
        if mapping:
            return mapping
        return TransactionReasonMapping.objects.create(reason=reason, delivery=delivery, regex=regex)
