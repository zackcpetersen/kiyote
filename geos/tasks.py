from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.models import Geo
from neutron.celery import app


# TODO come back to this when we fix elastic
# @app.task(name='geos.tasks.update_elastic_cache')
# def update_elastic_cache(geo_pk):
#     geo = Geo.objects.get(pk=geo_pk)
#     contract = geo.buyercontract if hasattr(geo, 'buyercontract') else geo.offercontract
#     elastic = ElasticSearchWrapper()
#     elastic.reindex_contracts([contract])
