from django_elasticsearch_dsl import Document, fields
from django_elasticsearch_dsl.registries import registry
import operator
import itertools

from elasticsearch_dsl import Q
from buyers.models import BuyerContract, OfferContract
from caps.models import Caps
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
    caps = fields.IntegerField()
    rpl = fields.IntegerField(attr="inherited_rpl")

    class Index:
        name = 'buyer_contract'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = BuyerContract

        fields = [
            'id',
            'tree_id',
            'lft',
            'rght',
        ]
        related_models = [Channel, OfferContract]

    def get_queryset(self):
        return super(BuyerContractDocument, self).get_queryset().select_related('caps').prefetch_related('channels',
                                                                                                         'offer_contracts')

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

    def get_descendants(self, contracts):
        all_filters = [Q(Q("match", tree_id=contract['tree_id']) & Q("range", lft={"gte": contract['lft'],
                                                                                   "lte": contract['rght']})) for
                       contract in contracts]
        full_query = Q('bool', should=all_filters, minimum_should_match=1)
        result = self.search().query(full_query).execute().hits
        return result

    def filter_descendants(self, contracts, contracts_to_remove):
        """
        Filters out descendants without making a call to ElasticSearch, contracts must have lft, rght, and tree_id
        attributes. Takes in a list of contracts and a contract of the descendants you want to remove.
        TODO: In pull request this search completed in 0.001299 seconds while Elastic get_descendants was .0557 when getting descendants
        of contract 1
        """

        # Sort the contracts based on tree_id
        get_attr = operator.attrgetter('tree_id')
        sorted_list = [list(g) for k, g in itertools.groupby(sorted(contracts, key=get_attr), get_attr)]

        descendants_to_remove = []
        for remove_contract in contracts_to_remove:
            if remove_contract.is_leaf_node():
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
        return not bool((self.rght - self.lft - 1) // 2)

    def build_query(self, contracts, extra_fields, path):
        query_list = []
        for contract in contracts:
            query = Q("match", **{path: contract['id']})
            query_list.append(Q(query))
        return Q('bool', must=[Q("match", **{field: extra_fields[field]}) for field in extra_fields], should=query_list,
                 minimum_should_match=1)

    def get_offers_query(self):
        offer_queries = []
        for offer_contract in self.offer_contracts:
            offer_query = Q("match", offer__id=offer_contract.offer.id)
            offer_queries.append(Q(offer_query))
        return Q('bool', must=offer_queries)
