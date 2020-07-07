from elasticsearch.helpers import bulk

from geos import constants as geos_constants
from geos.elastic.elasticsearch_router import ElasticSearchConnector
from geos.utils import chunk
from locations.models import LocationSetHash


class ElasticSearchWrapper(object):
    DEFAULT_ROW_LIMIT = 10000
    MAX_ROW_LIMIT = 200000
    MAX_CHANGESET_SIZE = 25000
    INDEX_NAME = geos_constants.ES_GEOS_INDEX

    def __init__(self):
        self.conn = ElasticSearchConnector.get_connection(self.INDEX_NAME)
        self.recently_indexed_hashes = list()
        self.locations = dict()
        self.current_location_list = list()

    def load_locations(self, locations_qs):
        for loc in locations_qs:
            self.locations[loc.id] = loc

    def expand_locations(self, locations_qs):
        self.load_locations(locations_qs)
        initial_locations = [x for x in self.locations.items()]
        for location_id, location in initial_locations:
            if location.scope != 'postal_code':
                self.expand_location(location)

    def expand_location(self, location):
        children_locations = location.get_descendants()
        for child_location in children_locations:
            if child_location.scope != 'postal_code':
                self.expand_location(child_location)
            self.locations[child_location.id] = child_location

    def get_location_docs(self, buyer_contract):
        doc_list = list()
        for _, loc in self.locations.items():
            doc_list.append(self.get_buyer_contract_loc_as_doc(
                buyer_contract, loc))
        return doc_list

    @staticmethod
    def get_buyer_contract_loc_as_doc(buyer_contract, location):
        loc_dict = {
            'hash_id': buyer_contract.locations_hash_id,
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

    def reindex_buyer_contracts(self, buyer_contracts):
        for buyer_contract in buyer_contracts:
            self.reindex_buyer_contract(buyer_contract)
        return self.current_location_list

    def get_current_locations(self, buyer_contract, limit=10):
        fq = ['hash_id:{}'.format(buyer_contract.locations_hash_id)]
        current_locations = self.conn.search(
            index=self.INDEX_NAME, q=fq, size=limit)
        hits = current_locations.get('hits', {})
        return hits

    @staticmethod
    def update_docs(insert_docs, delete_docs, current_location_list,
                    location_docs):
        indexed_locations_set = set()
        for loc_rec in current_location_list:
            loc = loc_rec['_source']
            loc_id = loc.get('location_id')

            if loc_id not in indexed_locations_set:
                indexed_locations_set.add(loc_id)
            else:
                # if location_id found in set then this is a duplicate
                delete_docs.add(loc_rec['_id'])

        expected_location_set = set()
        for doc in location_docs:
            location_id = doc['location_id']
            expected_location_set.add(location_id)
            if location_id not in indexed_locations_set:
                insert_docs.append(doc)

        for loc_rec in current_location_list:
            if loc_rec['_source']['location_id'] not in expected_location_set:
                delete_docs.add(loc_rec['_id'])

    def handle_update(self, insert_docs, delete_docs):
        try:
            if delete_docs:
                for segment in chunk(delete_docs, self.MAX_CHANGESET_SIZE):
                    segment_docs = [
                        {
                            '_op_type': 'delete',
                            '_index': self.INDEX_NAME,
                            '_id': d,
                        } for d in segment]
                    bulk(self.conn, segment_docs)
            if insert_docs:
                for segment in chunk(insert_docs, self.MAX_CHANGESET_SIZE):
                    bulk(self.conn, segment, index=self.INDEX_NAME)
        except Exception:
            pass

    def reindex_buyer_contract(self, buyer_contract):
        locations_qs = buyer_contract.geo.locations.all()

        if not locations_qs.exists():
            # Remove hash and continue if there is no recruitment area
            if buyer_contract.locations_hash:
                buyer_contract.locations_hash = None
                buyer_contract.save()
            return 0

        new_hash = LocationSetHash.objects.get_or_create_by_set(
            locations_qs)

        if buyer_contract.locations_hash != new_hash:
            buyer_contract.locations_hash = new_hash
            buyer_contract.save()

        if new_hash.hash_str in self.recently_indexed_hashes:
            return 0
        self.recently_indexed_hashes.append(new_hash.hash_str)

        insert_docs = list()
        delete_docs = set()

        self.expand_locations(locations_qs)
        location_docs = self.get_location_docs(buyer_contract)

        print('Found {} locations in Buyer Contract: {}'.format(
            len(location_docs), buyer_contract))

        current_locations = self.get_current_locations(buyer_contract)

        if current_locations.get('total').get('value', 0) == 0 and len(
                location_docs) == 0:
            return 0

        current_locations = self.get_current_locations(
            buyer_contract, current_locations.get('total').get('value', 0))

        self.current_location_list.extend(hit for hit in current_locations.get(
            'hits', []))

        self.update_docs(insert_docs, delete_docs, self.current_location_list,
                         location_docs)

        if insert_docs:
            print('Adding {} documents into index'.format(len(insert_docs)))
        if delete_docs:
            print('Removing {} documents from index'.format(len(delete_docs)))

        self.handle_update(insert_docs, delete_docs)

        current_locations = self.get_current_locations(buyer_contract)
        self.current_location_list.extend(hit for hit in current_locations.get(
            'hits', []))

        return self.current_location_list
