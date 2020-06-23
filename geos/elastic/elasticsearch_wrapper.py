from geos import constants as geos_constants
from geos.elastic.elasticsearch_router import ElasticSearchConnector


class ElasticSearchWrapper(object):
    DEFAULT_ROW_LIMIT = 10000
    MAX_ROW_LIMIT = 200000
    MAX_CHANGESET_SIZE = 25000
    SLEEP_TIME = 60
    INDEX_NAME = geos_constants.ES_GEOS_INDEX
    DOC_TYPE = 'locations'

    def __init__(self):
        self.conn = ElasticSearchConnector.get_connection(self.INDEX_NAME)

    def reindex_offers(self, offers):
        acc = 0
        offer_count = 0
        if isinstance(offers, (list, tuple, OfferQuerySet, OfferGroupQuerySet)):
            for offer in offers:
                acc += self._reindex_offer(offer)
                offer_count += 1
        else:
            acc += self._reindex_offer(offers)
            offer_count += 1
        return {'offers': offer_count, 'documents': acc}

    def _reindex_offer(self, offer):
        if isinstance(offer, Offer):
            locations_qs = offer.inherited_locations
        else:
            locations_qs = offer.locations.all()

        if not locations_qs.exists():
            # Remove hash and continue if there is no recruitment area
            msg = "Offer {} has an empty recruitment area."
            log.info(msg.format(offer.pk))
            if offer.locations_hash:
                msg = "Offer {} now has no recruitment area.  Removing hash..."
                log.info(msg.format(offer.pk))
                offer.locations_hash = None
                offer.save()
            return 0

        log.info("Reindex offer: {}".format(offer.pk))

        new_hash = LocationSetHash.objects.get_or_create_by_set(
            locations_qs)

        if offer.locations_hash != new_hash:
            msg = "Offer {} has a new hash: {}"
            log.info(msg.format(offer.pk, new_hash.hash_str))
            offer.locations_hash = new_hash
            offer.save()

        if new_hash.hash_str in self.recently_indexed_hashes:
            return 0
        msg = "Offer {} has hash that was not recently reindexed: {}"
        log.info(msg.format(offer.pk, new_hash.hash_str))
        self.recently_indexed_hashes.append(new_hash.hash_str)

        insert_docs = list()
        delete_docs = set()

        locs = self._get_offer_locs(offer, locations_qs)
        location_docs = locs.get_location_docs()

        current_locations = self._get_current_locations(offer, location_docs)

        if current_locations.get('total').get('value', 0) == 0 and len(location_docs) == 0:
            return 0

        log.info("  Offer: {}, ElasticSearch: {}, Expected: {}"
                  "".format(offer.pk,
                            current_locations.get('total').get('value', 0),
                            len(location_docs)))

        current_locations = self._get_current_locations(
            offer, location_docs, current_locations.get('total').get('value', 0))

        current_location_list = current_locations.get('hits', [])

        self._update_docs(
            insert_docs, delete_docs, current_location_list, location_docs)

        self._handle_update(offer, insert_docs, delete_docs)
        return len(insert_docs)+len(delete_docs)