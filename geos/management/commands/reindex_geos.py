from django.core.management.base import BaseCommand

from buyers.models import BuyerContract, OfferContract
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from neutron.utils import chunk


class Command(BaseCommand):
    help = 'Populate Search Index'
    elastic_wrapper = ElasticSearchWrapper()

    def handle(self, *args, **kwargs):
        buyer_contracts = BuyerContract.objects.all().order_by('pk')
        offer_contracts = OfferContract.objects.all().order_by('pk')

        for segment in chunk(buyer_contracts, 125):
            self.add_locations(segment)

        for segment in chunk(offer_contracts, 125):
            self.add_locations(segment)

    def add_locations(self, contract_segment):
        self.elastic_wrapper.reindex_contracts(
            contract_segment)
