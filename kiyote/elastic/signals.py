# encoding: utf-8
"""
A convenient way to attach django-elasticsearch-dsl to Django's signals and
cause things to index.
"""

from __future__ import absolute_import

import logging

from django_elasticsearch_dsl.signals import RealTimeSignalProcessor


class ElasticSignalProcessor(RealTimeSignalProcessor):
    def setup(self):
        super(ElasticSignalProcessor, self).setup()

    def handle_save(self, sender, instance, **kwargs):

        try:
            super(ElasticSignalProcessor, self).handle_save(sender, instance, **kwargs)
        except Exception as e:
            logging.error('Elastic Save Error', e)

    def handle_delete(self, sender, instance, **kwargs):
        try:
            super(ElasticSignalProcessor, self).handle_delete(sender, instance, **kwargs)
        except Exception as e:
            logging.error('Elastic Delete Error', e)
