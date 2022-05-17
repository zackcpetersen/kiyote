from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry

from geos.models import Geo
from neutron.elastic.document import Document


@registry.register_document
class GeoDocument(Document):
    locations = fields.ObjectField(properties={
        'id': fields.IntegerField(),
        'code': fields.TextField()
    })

    class Index:
        name = 'geos'
        settings = {
            'number_of_shards': 3,
            'number_of_replicas': 2
        }

    class Django:
        model = Geo

        fields = [
            'id'
        ]

    def get_queryset(self):
        return super(GeoDocument, self).get_queryset().prefetch_related('locations')
