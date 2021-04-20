from django.core.management.base import BaseCommand

from buyers.models import BuyerContract
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from neutron.utils import chunk


class Command(BaseCommand):
    help = 'Populate Search Index'
    elastic_wrapper = ElasticSearchWrapper()

    def handle(self, *args, **kwargs):
        buyer_contracts = BuyerContract.objects.all().order_by('pk')

        try:
            for segment in chunk(buyer_contracts, 125):
                self.add_locations(segment)
        except KeyboardInterrupt:
            pass

    def add_locations(self, buyer_contract_segment):
        try:
            self.elastic_wrapper.reindex_buyer_contracts(
                buyer_contract_segment)
        except Exception:
            pass
