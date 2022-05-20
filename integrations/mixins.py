from django.db import models

from integrations import exceptions as integration_exceptions

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadcurrent.forms import LeadCurrentSearchForm
from integrations.controllers.leadhoop.forms import LeadHoopSearchForm


class ApiIntegrationContractChannelMixin(models.Model):
    channels = models.ManyToManyField('partners.Channel', blank=True)

    class Meta:
        abstract = True

    def check_channels(self, partner_contract):
        if self.channels.filter(partnercontract=partner_contract).exists():
            return True, []
        return False, [integration_exceptions.ApiIntegrationChannelRestrictedException(
            self, partner_contract)]


class ApiIntegrationFormValidMixin:
    def integration_form_is_valid(self, data):
        form = eval(self.apiintegration.integration_type.form)(data)
        if form.is_valid():
            return True, []
        return False, [integration_exceptions.FormInvalidException(self, form.errors)]

    def integration_custom_form_is_valid(self, data):
        form = self.form.generate_scrub_form(data)
        if form.is_valid():
            return True, []
        return False, [integration_exceptions.FormInvalidException(self, form.errors)]
