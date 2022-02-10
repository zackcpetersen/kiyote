from django_elasticsearch_dsl import Document, fields
from django_elasticsearch_dsl.registries import registry

from leads.models import Lead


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

    # def get_instances_from_related(self, related_instance):
    #     if isinstance(related_instance, Offer):
    #         return related_instance.lead_set.all()
