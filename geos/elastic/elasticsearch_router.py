import re

from django.conf import settings

from elasticsearch import Elasticsearch


class ElasticSearchConnector():
    es_connection = None

    @classmethod
    def get_connection(cls, *indices):
        if not cls.es_connection:
            conn = Elasticsearch(settings.ELASTIC_SEARCH_URL)
            cls.es_connection = conn
        for index in indices:
            if not cls.es_connection.indices.exists(index):
                conf = cls.get_index_config(index)
                cls.es_connection.indices.create(index, body=conf)
        return cls.es_connection

    @classmethod
    def get_index_config(cls, index):
        conf = cls.INDEX_CONFIG.get(index)
        if conf:
            return conf

        # Try config by pattern match
        for pattern, index_name in cls.INDEX_PATTERN:
            if re.match(pattern, index):
                return cls.INDEX_CONFIG.get(index_name)

        # No special config found, return empty config
        return {}
