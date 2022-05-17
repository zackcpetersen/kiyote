from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry
from buyers.models import BuyerContract
from neutron.elastic.document import Document
from partners.models import Channel, PartnerContract


@registry.register_document
class ChannelDocument(Document):
    buyercontract_set = fields.ObjectField(properties={
        'id': fields.IntegerField(),
        'rpl': fields.IntegerField()
    })
    partnercontract_set = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })

    class Index:
        name = 'channels'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = Channel

        fields = [
            'id',
        ]
        related_models = [BuyerContract, PartnerContract]

    def get_queryset(self):
        return super(ChannelDocument, self).get_queryset()

    def get_instances_from_related(self, related_instance):
        """If related_models is set, define how to retrieve the Channel instance(s) from the related model.
        The related_models option should be used with caution because it can lead in the index
        to the updating of a lot of items.
        """
        if isinstance(related_instance, BuyerContract):
            return related_instance.channels.all()
        if isinstance(related_instance, PartnerContract):
            return related_instance.channel
