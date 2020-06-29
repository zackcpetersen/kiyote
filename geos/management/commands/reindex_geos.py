import logging

from django.core.management.base import BaseCommand

from buyers.models import Offer
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.utils import chunk

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Populate Search Index'
    elastic_wrapper = ElasticSearchWrapper()

    def handle(self, *args, **kwargs):
        offers = Offer.objects.all().order_by('pk')
        offer_count = offers.count()
        log.info("Found {} offers to be indexed.".format(offer_count))

        offers_returned = 0
        docs_inserted = 0

        try:
            for segment in chunk(offers, 125):
                res = self.add_locations(segment)
                offers_returned += res.get('offers', 0)
                docs_inserted += res.get('documents', 0)
        except KeyboardInterrupt:
            log.info('Caught KeyboardInterrupt.  Cleaning up...')

    def add_locations(self, offer_iter):
        try:
            return self.elastic_wrapper.reindex_offers(offer_iter)
        except Exception as e:
            print("Error in reindex_offers(): {}".format(e))
            print(e)
            return dict()
