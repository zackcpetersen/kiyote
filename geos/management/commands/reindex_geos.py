import logging

from django.core.management.base import BaseCommand

from buyers.models import BuyerContract
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.utils import chunk

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Populate Search Index'
    elastic_wrapper = ElasticSearchWrapper()

    def handle(self, *args, **kwargs):
        buyer_contracts = BuyerContract.objects.all().order_by('pk')

        offers_returned = 0
        docs_inserted = 0

        try:
            for segment in chunk(buyer_contracts, 125):
                res = self.add_locations(segment)
                offers_returned += res.get('offers', 0)
                docs_inserted += res.get('documents', 0)
        except KeyboardInterrupt:
            log.info('Caught KeyboardInterrupt.  Cleaning up...')

    def add_locations(self, offer_iter):
        try:
            return self.elastic_wrapper.reindex_buyer_contracts(offer_iter)
        except Exception as e:
            print("Error in reindex_offers(): {}".format(e))
            print(e)
            return dict()
