from django.db import models

from neutron.mixins import TimestampMixin


class ParentSearch(TimestampMixin, models.Model):
    vertical = models.ForeignKey('contracts.Vertical',
                                 related_name='searches',
                                 on_delete=models.PROTECT)
    campaign = models.ForeignKey('partners.Campaign',
                                 related_name='searches',
                                 on_delete=models.PROTECT)
    search_params = models.JSONField()

    def __str__(self):
        return '{} - {}'.format(self.vertical, self.created_at.strftime('%Y-%m-%d %H:%m:%S'))


class InternalSearch(TimestampMixin, models.Model):
    parent = models.ForeignKey(ParentSearch, on_delete=models.CASCADE,
                               related_name='internal_searches')
    offer_hashes = models.JSONField()
    vendable_offers = models.ManyToManyField('buyers.Offer', related_name='internal_searches')
    response = models.JSONField()

    def __str__(self):
        return '{} - Parent: {} - Offers: {}'.format(
            self.__class__.__name__, self.parent, self.vendable_offers.values_list('pk', flat=True))
