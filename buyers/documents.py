from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry
import operator
import itertools

from elasticsearch_dsl import Q
from buyers.models import BuyerContract, OfferContract
from neutron.elastic.document import Document
from partners.models import Channel


@registry.register_document
class BuyerContractDocument(Document):
    channels = fields.ObjectField(properties={
        'id': fields.IntegerField(),
    })
    offer_contracts = fields.ObjectField(properties={
        'id': fields.IntegerField(),
        'offer': fields.ObjectField(properties={
            'id': fields.IntegerField()
        })
    })
    buyer_group = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })
    geo = fields.IntegerField()
    caps = fields.IntegerField()
    rpl = fields.IntegerField(attr="inherited_rpl")

    class Index:
        name = 'buyer_contracts'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = BuyerContract

        fields = [
            'id',
            'tree_id',
            'level',
            'lft',
            'rght',
            'inherit_geos',
            'status'
        ]
        related_models = [Channel, OfferContract]

    def get_queryset(self):
        return super(BuyerContractDocument, self).get_queryset().prefetch_related('channels', 'offer_contracts')

    def get_instances_from_related(self, related_instance):
        """
          Everytime a Channel is updated will reindex buyercontracts associated with that channel.
        """
        if isinstance(related_instance, Channel):
            return related_instance.buyercontract_set.all()
        if isinstance(related_instance, OfferContract):
            return related_instance.parent

    # handles one_to_one
    def prepare_caps(self, instance):
        return instance.caps.id

    def prepare_geo(self, instance):
        return instance.geo.id

    def is_root_node(self):
        return self.level == 0

    def get_ancestors(self, execute=True):
        filter = Q(Q("match", tree_id=self.tree_id) & Q("range", lft={"lte": self.lft}) & Q("range", rght={
            "gte": self.rght}))
        if self.is_root_node():
            return self if execute else self.search().query(filter)
        else:
            result = self.search().query(filter)
            return result.execute() if execute else result

    def get_descendants(self, contracts=None):
        if contracts:
            # returns contracts passed in and their descendants
            all_filters = [Q(Q("match", tree_id=contract['tree_id']) & Q("range", lft={"gte": contract['lft'],
                                                                                       "lte": contract['rght']}) & Q(
                "exists", field="offer_contracts")) for
                           contract in contracts]
            full_query = Q('bool', should=all_filters, minimum_should_match=1)
            result = self.search().query(full_query).execute().hits
        elif self.id:
            filter = Q(Q("match", tree_id=self.tree_id) & Q("range", lft={"gte": self.lft,
                                                                          "lte": self.rght}))
            result = self.search().query(filter).execute().hits
        else:
            return []
        return result

    def filter_descendants(self, contracts, contracts_to_remove):
        """
        Filters out descendants without making a call to ElasticSearch, contracts must have lft, rght, and tree_id
        attributes. Takes in a list of contracts and contracts that you want to remove and takes out those contracts and their descendants.
        This search completed in 0.001299 seconds while Elastic get_descendants was .0557 when getting descendants
        of contract 1
        """

        # Sort the contracts based on tree_id
        get_attr = operator.attrgetter('tree_id')
        sorted_list = [list(g) for k, g in itertools.groupby(sorted(contracts, key=get_attr), get_attr)]

        descendants_to_remove = [contract.id for contract in contracts_to_remove]
        for remove_contract in contracts_to_remove:
            if BuyerContractDocument(**remove_contract.to_dict()).is_leaf_node():
                continue
            for tree_list in sorted_list:
                # This is so we don't loop over contracts that are not in the same tree as the remove_contract
                if tree_list[0].tree_id != remove_contract.tree_id:
                    break
                for contract in tree_list:
                    if contract.lft >= remove_contract.lft or contract.lft <= remove_contract.rght:
                        descendants_to_remove.append(contract.id)

        # Returns a list of contracts that were not descendants of contracts_to_remove or within contracts_to_remove
        if descendants_to_remove:
            return list(filter(lambda x: (x.id not in descendants_to_remove), contracts))
        else:
            return contracts

    def is_leaf_node(self):
        """
        Returns ``True`` if this model instance is a leaf node (it has no
        children), ``False`` otherwise.
        """
        return not bool((self.rght - self.lft - 1) // 2)

    def build_query(self, contracts, extra_fields, path):
        query_list = []
        for contract in contracts:
            query = Q("match", **{path: contract['id']})
            query_list.append(Q(query))
        return Q('bool', must=[Q("match", **{field: extra_fields[field]}) for field in extra_fields], should=query_list,
                 minimum_should_match=1)

    def get_offers_query(self, contracts=None):
        offer_queries = []
        if contracts:
            for contract in contracts:
                for offer_contract in contract.offer_contracts:
                    offer_query = Q("match", offer__id=offer_contract.offer.id)
                    offer_queries.append(Q(offer_query))
        else:
            for offer_contract in self.offer_contracts:
                offer_query = Q("match", offer__id=offer_contract.offer.id)
                offer_queries.append(Q(offer_query))
        return Q('bool', must=offer_queries)

    @staticmethod
    def filter_by_id(contracts, ids):
        return list(filter(lambda x: (x.id not in ids), contracts))
