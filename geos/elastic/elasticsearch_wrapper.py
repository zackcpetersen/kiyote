from buyers.models import Offer
from geos import constants as geos_constants
from geos.elastic.elasticsearch_router import ElasticSearchConnector
from locations.models import LocationSetHash


class ElasticSearchWrapper(object):
    DEFAULT_ROW_LIMIT = 10000
    MAX_ROW_LIMIT = 200000
    MAX_CHANGESET_SIZE = 25000
    SLEEP_TIME = 60
    INDEX_NAME = geos_constants.ES_GEOS_INDEX
    DOC_TYPE = 'locations'

    def __init__(self):
        self.conn = ElasticSearchConnector.get_connection(self.INDEX_NAME)
        self.recently_indexed_hashes = list()
        self.locations = dict()

    def load_locations(self, locations_qs):
        for loc in locations_qs:
            self.locations[loc.id] = loc

    def expand_locations(self, locations_qs):
        self.load_locations(locations_qs)
        initial_locations = [x for x in self.locations.items()]
        for loc_id, loc in initial_locations:
            if loc.scope != 'postal_code':
                self.expand_location(loc)

    def expand_location(self, loc):
        new_locations = self.cache.get_location_children(loc.id)
        for new_loc in new_locations:
            if new_loc.scope != 'postal_code':
                self.expand_location(new_loc)
            self.locations[new_loc.id] = new_loc

    def get_location_docs(self, offer):
        doc_list = list()
        for _, loc in self.locations.items():
            doc_list.append(self.get_offer_loc_as_doc(offer, loc))
        return doc_list

    @staticmethod
    def get_offer_loc_as_doc(offer, location):
        loc_dict = {
            'hash_id': offer.locations_hash_id,
            'location_id': location.id,
            'code': location.code,
            'scope': location.scope,
        }
        if location.scope == 'postal_code':
            loc_dict.update(
                {'region': {
                    'code': location.parent.parent.code,
                    'scope': location.parent.parent.scope,
                    'location_id': location.parent.parent.id,
                }})
        elif location.scope == 'city':
            loc_dict.update(
                {'region': {
                    'code': location.parent.code,
                    'scope': location.parent.scope,
                    'location_id': location.parent.id,
                }})

        return loc_dict

    def reindex_offers(self, offers):
        documents = 0
        offer_count = 0
        for offer in offers:
            documents += self.reindex_offer(offer)
            offer_count += 1
        return {'offers': offer_count, 'documents': documents}

    def get_current_locations(self, offer, limit=10):
        fq = ['hash_id:{}'.format(offer.locations_hash_id)]
        current_locations = self.conn.search(
            index=self.INDEX_NAME, doc_type=self.DOC_TYPE,
            q=fq, size=limit)
        hits = current_locations.get('hits', {})
        return hits

    def reindex_offer(self, offer):
        locations_qs = offer.contract.geo.locations.all()

        if not locations_qs.exists():
            # Remove hash and continue if there is no recruitment area
            if offer.locations_hash:
                offer.locations_hash = None
                offer.save()
            return 0

        new_hash = LocationSetHash.objects.get_or_create_by_set(
            locations_qs)

        if offer.locations_hash != new_hash:
            offer.locations_hash = new_hash
            offer.save()

        if new_hash.hash_str in self.recently_indexed_hashes:
            return 0
        self.recently_indexed_hashes.append(new_hash.hash_str)

        insert_docs = list()
        delete_docs = set()

        self.expand_locations(locations_qs)
        location_docs = self.get_location_docs(offer)

        current_locations = self.get_current_locations(offer)

        if current_locations.get('total').get('value', 0) == 0 and len(location_docs) == 0:
            return 0

        current_locations = self.get_current_locations(
            offer, current_locations.get('total').get('value', 0))

        current_location_list = current_locations.get('hits', [])

        self._update_docs(
            insert_docs, delete_docs, current_location_list, location_docs)

        self._handle_update(offer, insert_docs, delete_docs)
        return len(insert_docs)+len(delete_docs)
