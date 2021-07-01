from django.db import models

from buyers.response_parsers import BUYER_RESPONSE_PARSERS
from deliveries import DELIVERY_METHODS
from integrations.response_parsers import INTEGRATION_RESPONSE_PARSERS
from neutron.mixins import TimestampMixin


class Deliveries(TimestampMixin, models.Model):
    target = models.CharField(max_length=255)
    test_target = models.CharField(max_length=255, blank=True, null=True)
    headers = models.JSONField(default=dict)
    type = models.CharField(max_length=255, choices=DELIVERY_METHODS)

    def get_type_delivery(self):
        if hasattr(self, 'buyerdelivery'):
            return self.buyerdelivery
        elif hasattr(self, 'integrationdelivery'):
            return self.integrationdelivery
        raise NotImplementedError('You must use a subclassed delivery type')


class BuyerDelivery(Deliveries):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=BUYER_RESPONSE_PARSERS)


class IntegrationDelivery(Deliveries):
    integration_contract = models.ForeignKey('integrations.ApiIntegrationContract',
                                             on_delete=models.PROTECT,
                                             related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=INTEGRATION_RESPONSE_PARSERS)
