from leads.stages import *
from neutron.celery import celery_app


class LeadSubmissionController:
    def __init__(self, lead, stages):
        self.lead = lead
        self.stages = stages
        self.execute_stages.delay(self.lead.pk, self.stages)

    @staticmethod
    @celery_app.task
    def execute_stages(lead, stages):
        for stage_name, stage_description, stage_class_name in stages:
            if stage_class_name == 'DeliveryStage':
                stage = eval(stage_class_name)(lead)
                stage.process()
