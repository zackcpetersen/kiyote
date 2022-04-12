import copy
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django_elasticsearch_dsl.management.commands.search_index import Command as ElasticCommand
from django_tenants.utils import get_tenant_model, tenant_context

from django_elasticsearch_dsl.registries import registry

from organizations.models import Domain, Organization

from elasticsearch import Elasticsearch

es = Elasticsearch(settings.ELASTIC_SEARCH_URL)


class Command(BaseCommand):
    help = "Creates elastic indexes for each organization."

    def handle(self, *args, **kwargs):
        tenants = get_tenant_model().objects.all()
        # Search all Indices and delete any that don't start with . (typically kibana indexes, and config indexes)
        for indice in es.indices.get('*'):
            if indice[0] != '.':
                self.stdout.write("Deleting index {}".format(indice))
                es.indices.delete(index=indice, ignore=[400, 404])
        tenant_indexes = [indice._name for indice in registry.get_indices()]

        # For each tenant create an index and then populate that index with data from the tenant
        for tenant in tenants:
            for indice in tenant_indexes:
                indice_name = '{}_{}'.format(tenant.schema_name, indice)
                es.indices.create(index=indice_name)
                print('Creating index {}'.format(indice_name))

            with tenant_context(tenant):
                for document in copy.deepcopy(registry.get_documents()):
                    self.stdout.write("Indexing {} objects {}".format(
                        document().get_queryset().count(),
                        document.django.model.__name__)
                    )
                    qs = document().get_indexing_queryset()
                    document().update(qs, parallel=False, refresh=None)

    def _get_models(self, args):
        """
        Get Models from registry that match the --models args
        """
        if args:
            models = []
            for arg in args:
                arg = arg.lower()
                match_found = False

                for model in registry.get_models():
                    if model._meta.app_label == arg:
                        models.append(model)
                        match_found = True
                    elif '{}.{}'.format(
                            model._meta.app_label.lower(),
                            model._meta.model_name.lower()
                    ) == arg:
                        models.append(model)
                        match_found = True

                if not match_found:
                    raise CommandError("No model or app named {}".format(arg))
        else:
            models = registry.get_models()

        return set(models)
