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
