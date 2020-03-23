from leads.stages import *

class LeadSubmissionController:
    def __init__(self, lead, stages):
        self.lead = lead
        self.stages = stages
        self.execute_stages()

    def execute_stages(self):
        for stage_name, stage_description, stage_class_name in self.stages:
            stage = eval(stage_class_name)(self.lead)
            stage.process()


