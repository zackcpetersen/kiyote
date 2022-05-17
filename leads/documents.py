from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry

from leads.models import Lead
from neutron.elastic.document import Document


@registry.register_document
class LeadDocument(Document):
    offer = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })
    data = fields.ObjectField(properties={
        'lead_data': fields.ObjectField(properties={
            'email': fields.TextField()
        })
    })

    class Index:
        name = 'leads'
        settings = {
            'number_of_shards': 5,
            'number_of_replicas': 3
        }

    class Django:
        model = Lead

        fields = [
            'sold_at'
        ]
        # Shouldn't be necessary to have Offer be related as the id of Offer shouldn't change
        # related_models = [Offer]

    def get_queryset(self):
        return super(LeadDocument, self).get_queryset().select_related('offer')
