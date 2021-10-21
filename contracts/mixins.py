from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver

from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from deliveries.models import BuyerDelivery, IntegrationDelivery, Deliveries
from forms.models import Form

# LEAVE IMPORTED TYPES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from buyers.preprocessors import *
from deliveries.types import *


def check_contract_vertical(instance):
    if (parent := instance.parent) or instance.vertical:
        if parent and parent.vertical != instance.vertical:
            raise contract_exceptions.InheritedVerticalException()
        elif parent and parent.vertical and not instance.vertical:
            instance.vertical = parent.vertical
    else:
        raise contract_exceptions.VerticalRequiredException(instance)


@receiver(pre_save, sender='buyers.BuyerContract')
def check_buyer_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='integrations.ApiIntegrationContract')
def check_integration_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='contracts.Vertical')
def add_vertical_form(sender, instance, **kwargs):
    if not instance.form:
        instance.form = Form.objects.create()


@receiver(pre_save, sender='contracts.ContractRelation')
def check_contract_relations(sender, instance, **kwargs):
    """
    Check that either buyer_contract or integration_contract exists and NOT both
    """
    both_contracts = instance.buyer_contract and instance.integration_contract
    neither_contracts = not instance.buyer_contract and not instance.integration_contract
    if both_contracts or neither_contracts:
        raise contract_exceptions.ContractRelationException()


pre_save.connect(check_buyer_contract_vertical, sender='buyers.BuyerContract')
pre_save.connect(check_integration_contract_vertical, sender='integrations.ApiIntegrationContract')
pre_save.connect(add_vertical_form, sender='contracts.Vertical')
pre_save.connect(check_contract_relations, sender='contracts.ContractRelation')


class ContractFormMixin(models.Model):
    form = models.OneToOneField(Form, null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.form is None:
            self.form = Form.objects.create()
        super(ContractFormMixin, self).save(*args, **kwargs)


class StatusMixin(models.Model):
    # todo is_active vendability check
    status = models.CharField(max_length=40,
                              choices=contract_constants.CONTRACT_STATUS_CHOICES,
                              default=contract_constants.STATUS_PAUSED)

    class Meta:
        abstract = True


class ScheduledStartMixin(models.Model):
    activate_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        abstract = True


class ContractDeliveriesMixin:
    """
    Only to be used with Buyer and Api Integration Contracts
    """
    def attempt_deliveries(self, lead_data):
        class_name = self.__class__.__name__
        if class_name in ['BuyerContract', 'ApiIntegrationContract']:
            output_deliveries = []
            ancestor_deliveries = self.get_ancestors(ascending=True, include_self=True).filter(
                deliveries__isnull=False).values_list('deliveries__pk', flat=True)

            if class_name == 'BuyerContract':
                deliveries = BuyerDelivery.objects.filter(pk__in=ancestor_deliveries).order_by('order')
            else:
                deliveries = IntegrationDelivery.objects.filter(pk__in=ancestor_deliveries).order_by('order')

            for delivery in deliveries:
                testing = True if delivery.get_delivery_contract.inherited_status == contract_constants.STATUS_TESTING else False
                delivery_instance = eval(delivery.type)(lead_data, delivery, testing=testing)
                output_deliveries.append(delivery_instance.deliver())
            return output_deliveries
        raise NotImplementedError('Deliveries mixin can only be used on Buyer and Api Integration Contracts')
