from django.conf import settings
from elasticsearch import Elasticsearch

from geos import constants


class ElasticSearchConnector():
    es_connection = None

    INDEX_CONFIG = {
        constants.ES_GEOS_INDEX: {
            'mappings': {
                'properties': {
                    'code': {
                        'type': 'keyword',
                        'fields': {
                            'raw': {'type': 'keyword',
                                    'index': 'false'},
                        },
                    },
                    'scope': {
                        'type': 'keyword',
                        'index': 'false',
                    },
                    'region': {
                        'type': 'nested',
                    },
                },
            },
        },
    }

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
        return {}
