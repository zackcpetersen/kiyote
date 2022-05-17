from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry
from buyers.models import BuyerContract
from contracts.models import ContractRelation
from neutron.elastic.document import Document
from partners.models import PartnerContract


@registry.register_document
class ContractRelationDocument(Document):
    buyer_contract = fields.ObjectField(properties={
        'id': fields.IntegerField(),
    })
    partner_contract = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })
    caps = fields.IntegerField()

    class Index:
        name = 'contract_relations'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = ContractRelation

        fields = [
            'id',
            'suppressed'
        ]
        related_models = [BuyerContract, PartnerContract]

    def prepare_caps(self, instance):
        return instance.caps.id

    def get_queryset(self):
        return super(ContractRelationDocument, self).get_queryset()

    def get_instances_from_related(self, related_instance):
        """If related_models is set, define how to retrieve the Contract instance(s) from the related model.
        The related_models option should be used with caution because it can lead in the index
        to the updating of a lot of items.
        """
        if isinstance(related_instance, BuyerContract):
            return related_instance.contract_relations.all()
        if isinstance(related_instance, PartnerContract):
            return related_instance.contract_relations.all()
