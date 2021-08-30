from django.db import models

from neutron.mixins import DeletionProtectionMixin, TimestampMixin


class ParentSearch(TimestampMixin, DeletionProtectionMixin, models.Model):
    vertical = models.ForeignKey('contracts.Vertical',
                                 related_name='searches',
                                 on_delete=models.PROTECT)
    campaign = models.ForeignKey('partners.Campaign',
                                 related_name='searches',
                                 on_delete=models.PROTECT)
    search_params = models.JSONField(default=dict)
    integration_search_exceptions = models.JSONField(default=dict)

    def __str__(self):
        return '{} - {}'.format(self.vertical, self.created_at.strftime('%Y-%m-%d %H:%m:%S'))


class InternalSearch(TimestampMixin, models.Model):
    parent = models.ForeignKey(ParentSearch, on_delete=models.CASCADE,
                               related_name='internal_searches')
    offer_hashes = models.JSONField(default=dict)
    response = models.JSONField(default=dict)

    def __str__(self):
        return '{} - Parent: {} - Offers: {}'.format(
            self.__class__.__name__, self.parent, self.offer_hashes)
