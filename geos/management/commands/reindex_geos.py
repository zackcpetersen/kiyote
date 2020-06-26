import logging
import time
import traceback

from django.conf import settings
from django.core.management.base import BaseCommand
from itertools import zip_longest

from buyers.models import Offer
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper

log = logging.getLogger(__name__)


def chunk(iterable, chunksize):
    for segment in zip_longest(*[iter(iterable)] * chunksize,
                               fillvalue=None):
        yield [x for x in segment if x is not None]


class Command(BaseCommand):
    help = 'Populate Search Index'
    elastic_wrapper = ElasticSearchWrapper()

    def handle(self, *args, **kwargs):
        start_time = int(time.time())

        offers = Offer.objects.all().order_by('pk')
        offer_count = offers.count()
        log.info("Found {} offers to be indexed.".format(offer_count))

        offers_returned = 0
        docs_inserted = 0

        try:
            for segment in chunk(offers, 125):
                res = self.add_locations(segment)
                secs = int(time.time()) - start_time
                offers_returned += res.get('offers', 0)
                docs_inserted += res.get('documents', 0)
                progress_percent = float(
                    offers_returned) / float(offer_count) * 100
                msg = '{:.2f} ({:.1f} minutes) Inserted {} documents ' \
                      'so far.'
                log.info(
                    msg.format(progress_percent, secs / 60.0, docs_inserted))
        except KeyboardInterrupt:
            log.info('Caught KeyboardInterrupt.  Cleaning up...')

    def add_locations(self, offer_iter):
        try:
            return self.elastic_wrapper.reindex_offers(offer_iter)
        except Exception as e:
            print("Error in reindex_offers(): {}".format(e))
            traceback.print_exc()
            print(e)
            return dict()
