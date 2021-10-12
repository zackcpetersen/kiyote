from django.db.models import F, Value
from elasticsearch.helpers import bulk

from geos import constants as geos_constants
from geos.elastic.elasticsearch_router import ElasticSearchConnector
from locations import constants as location_constants
from locations.models import Location, LocationSetHash
from neutron.utils import chunk


class ElasticSearchWrapper(object):
    DEFAULT_ROW_LIMIT = 10000
    MAX_ROW_LIMIT = 200000
    MAX_CHANGESET_SIZE = 25000
    INDEX_NAME = geos_constants.ES_GEOS_INDEX

    def __init__(self):
        self.conn = ElasticSearchConnector.get_connection(self.INDEX_NAME)
        self.locations = Location.objects.none()
        self.recently_indexed_hashes = []
        self.current_location_list = []

    @staticmethod
    def get_buyer_contract_loc_as_doc(contract, location):
        location_dict = {
            'hash_id': contract.locations_hash_id,
            'location_id': location.id,
            'code': location.code,
            'scope': location.scope,
        }
        if location.scope == location_constants.SCOPE_POSTAL_CODE:
            location_dict.update(
                {'region': {
                    'code': location.parent.parent.code,
                    'scope': location.parent.parent.scope,
                    'location_id': location.parent.parent.id,
                }})
        elif location.scope == location_constants.SCOPE_CITY:
            location_dict.update(
                {'region': {
                    'code': location.parent.code,
                    'scope': location.parent.scope,
                    'location_id': location.parent.id,
                }})

        return location_dict

    def reindex_contracts(self, contracts):
        for contract in contracts:
            self.reindex_contract(contract)
        return self.current_location_list

    def get_current_locations(self, contract, limit=10):
        fq = ['hash_id:{}'.format(contract.locations_hash_id)]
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

    @staticmethod
    def get_locations(contract):
        """
        Returns inherited locations if `inherit_geos` is True
        Returns parent locations if contract is an OfferContract - even if inherit is False
        """
        locations_qs = Location.objects.none()
        starting_contract, class_name = contract.get_contract_type()
        offer_contract = True if class_name == 'OfferContract' else False

        if contract.inherit_geos:
            ancestor_locations = starting_contract.get_ancestors(include_self=True).filter(
                geo__locations__isnull=False).values_list('geo__locations__pk', flat=True)
            locations_qs |= Location.objects.filter(pk__in=ancestor_locations)
        locations_qs |= contract.geo.locations.all()
        if offer_contract:
            locations_qs |= contract.parent.geo.locations.all()

        return locations_qs

    def reindex_contract(self, contract):
        locations_qs = self.get_locations(contract)

        if not locations_qs.exists():
            # Remove hash and continue if there is no recruitment area
            if contract.locations_hash:
                contract.locations_hash = None
                contract.save()
            return

        # Get or create Location hash
        new_hash = LocationSetHash.objects.get_or_create_by_set(locations_qs)

        if contract.locations_hash != new_hash:
            contract.locations_hash = new_hash
            contract.save()

        if new_hash.hash_str in self.recently_indexed_hashes:
            return
        self.recently_indexed_hashes.append(new_hash.hash_str)

        insert_docs = list()
        delete_docs = set()

        # Add all queryset descendants to self.locations
        self.locations |= Location.objects.get_queryset_descendants(locations_qs, include_self=True)
        location_docs = self.locations.values(
            'code', 'scope', location_id=F('id'), hash_id=Value(contract.locations_hash_id))

        current_locations = self.get_current_locations(contract)
        if not current_locations.get('total', {}).get('value') and not location_docs:
            return

        current_locations = self.get_current_locations(contract, current_locations.get('total', {}).get('value', 0))
        self.current_location_list.extend(hit for hit in current_locations.get('hits', []))

        # Update elastic
        self.update_docs(insert_docs, delete_docs, self.current_location_list, location_docs)
        self.handle_update(insert_docs, delete_docs)
        current_locations = self.get_current_locations(contract)
        self.current_location_list.extend(hit for hit in current_locations.get(
            'hits', []))

        return self.current_location_list
