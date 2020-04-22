from django.conf import settings

import os
from tenant_schemas_celery.app import CeleryApp

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'neutron.settings')

celery_app = CeleryApp('neutron')
celery_app.config_from_object('django.conf:settings', namespace='CELERY')
celery_app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)
