from django.db import models


class Lead(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    campaign = models.ForeignKey(
        'partners.Campaign', default=None, blank=True, null=True,
        on_delete=models.PROTECT)

    offer = models.ForeignKey(
        'buyers.Offer', null=True, blank=True, on_delete=models.PROTECT)
