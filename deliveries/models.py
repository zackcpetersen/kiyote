from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from buyers.response_parsers import BUYER_RESPONSE_PARSERS
from buyers.preprocessors import BUYER_PREPROCESSORS
from deliveries import DELIVERY_METHODS
from integrations.response_parsers import INTEGRATION_RESPONSE_PARSERS
from neutron.mixins import DeletionProtectionMixin, TimestampMixin


@receiver(pre_save, sender='deliveries.IntegrationDelivery')
def auto_add_integration_delivery_target(sender, instance, **kwargs):
    if not instance.target and hasattr(instance, 'integration_contract'):
        instance.target = instance.integration_contract.apiintegration.submit_url


def set_revenue_method(contract, delivery):
    if not contract.get_ancestors(include_self=True).filter(revenue_method__isnull=False).exists():
        contract.revenue_method = delivery
        contract.save()


@receiver(post_save, sender='deliveries.IntegrationDelivery')
def auto_add_integration_delivery_contract_revenue_method(sender, instance, **kwargs):
    set_revenue_method(instance.integration_contract, instance)


@receiver(post_save, sender='deliveries.BuyerDelivery')
def auto_add_buyer_delivery_contract_revenue_method(sender, instance, **kwargs):
    set_revenue_method(instance.buyer_contract, instance)


pre_save.connect(auto_add_integration_delivery_target,
                 sender='deliveries.IntegrationDelivery')
post_save.connect(auto_add_integration_delivery_contract_revenue_method,
                  sender='deliveries.IntegrationDelivery')
post_save.connect(auto_add_buyer_delivery_contract_revenue_method,
                  sender='deliveries.BuyerDelivery')


class Delivery(TimestampMixin, DeletionProtectionMixin, models.Model):
    target = models.CharField(max_length=255)
    test_target = models.CharField(max_length=255, blank=True, null=True)
    type = models.CharField(max_length=255, choices=DELIVERY_METHODS)
    #
    # def get_type_delivery(self):
    #     if hasattr(self, 'buyerdelivery'):
    #         return self.buyerdelivery
    #     elif hasattr(self, 'integrationdelivery'):
    #         return self.integrationdelivery
    #     raise NotImplementedError('You must use a subclassed delivery type')

    # @property
    # def get_delivery_contract(self):
    #     contract = self.get_type_delivery()
    #     if isinstance(contract, BuyerDelivery):
    #         return contract.buyer_contract
    #     elif isinstance(contract, IntegrationDelivery):
    #         return contract.integration_contract


class BuyerDelivery(models.Model):
    base_delivery = models.ForeignKey('deliveries.Delivery', on_delete=models.PROTECT)
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=BUYER_RESPONSE_PARSERS)
    preprocessor = models.CharField(max_length=255, blank=True, null=True,
                                    choices=BUYER_PREPROCESSORS)
    headers = models.JSONField(blank=True, null=True, help_text='For request headers on HttpPost or Subject for Email')

    class Meta:
        verbose_name_plural = 'Buyer Deliveries'


class IntegrationDelivery(models.Model):
    base_delivery = models.ForeignKey('deliveries.Delivery', on_delete=models.PROTECT)
    integration_contract = models.ForeignKey('integrations.ApiIntegrationContract',
                                             on_delete=models.PROTECT,
                                             related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=INTEGRATION_RESPONSE_PARSERS)
    headers = models.JSONField(blank=True, null=True, help_text='For request headers on HttpPost or Subject for Email')

    class Meta:
        verbose_name_plural = 'Integration Deliveries'
