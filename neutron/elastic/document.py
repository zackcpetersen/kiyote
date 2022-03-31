from django_elasticsearch_dsl.documents import DocType
from django.db import connection


class Document(DocType):
    def __init__(self, **kwargs):
        super(Document, self).__init__(**kwargs)

    def update(self, *args, **kwargs):
        """
        Overrides the update from django_elasticsearch_dsl in order to change index
        """
        original_index_name = self._index._name
        self._index._name = '{}_{}'.format(connection.get_schema(), self._index._name)
        super(Document, self).update(*args, **kwargs)
        self._index._name = original_index_name\

    @classmethod
    def search(cls, using=None, index=None):
        index_name = '{}_{}'.format(connection.get_schema(), cls._default_index())
        return super(Document, cls).search(using=None, index=index_name)

