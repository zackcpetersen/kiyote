from django_elasticsearch_dsl import fields
from django_elasticsearch_dsl.registries import registry

from caps.models import Caps, MonthCap, DayCap
from neutron.elastic.document import Document


@registry.register_document
class MonthCapDocument(Document):
    parent = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })
    date = fields.DateField()

    class Index:
        name = 'month_caps'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = MonthCap

        fields = [
            'limit'
        ]
        related_models = [Caps]

    def get_queryset(self):
        return super(MonthCapDocument, self).get_queryset().select_related('parent')

    def get_instances_from_related(self, related_instance):
        """If related_models is set, define how to retrieve the Cap instance(s) from the related model.
        The related_models option should be used with caution because it can lead in the index
        to the updating of a lot of items.
        """
        if isinstance(related_instance, Caps):
            return related_instance.monthcap_set.all()


@registry.register_document
class DayCapDocument(Document):
    parent = fields.ObjectField(properties={
        'id': fields.IntegerField()
    })

    class Index:
        name = 'day_caps'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 1
        }

    class Django:
        model = DayCap

        fields = [
            'date',
            'limit'
        ]
        related_models = [Caps]

    def get_queryset(self):
        return super(DayCapDocument, self).get_queryset().select_related('parent')

    def get_instances_from_related(self, related_instance):
        """If related_models is set, define how to retrieve the DayCap instance(s) from the related model.
        The related_models option should be used with caution because it can lead in the index
        to the updating of a lot of items.
        """
        if isinstance(related_instance, Caps):
            return related_instance.monthcap_set.all()
