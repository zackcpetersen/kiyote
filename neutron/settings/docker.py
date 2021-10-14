from .base import *

DEBUG = True

INSTALLED_APPS += [
    'debug_toolbar'
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware'
]

CORS_ORIGIN_WHITELIST = [
    'http://localhost:8080',
    'http://0.0.0.0:8080'
]

DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'neutron',
        'USER': 'neutron',
        'PASSWORD': 'neutron',
        'HOST': 'postgresql',
        'PORT': '5432'
    }
}

INTERNAL_IPS = ['127.0.0.1']

CELERY_BROKER_URL = 'redis://redis:6379'
CELERY_TASK_ALWAYS_EAGER = False

# Comment out settings below to switch out of DB admin to handle tasks
CELERY_RESULT_BACKEND = 'redis://redis:6379'
# CELERY_RESULT_BACKEND = 'django-db'
CELERY_CACHE_BACKEND = 'django-cache'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

USE_ELASTIC = False
# TODO this url still needs testing
ELASTIC_SEARCH_URL = 'elasticsearch://localhost:9200'

# Email Settings
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_HOST_USER = 'dev@neutroninteractive.com'
EMAIL_HOST_PASSWORD = 'p4c0t4c0'
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = 'dev@neutroninteractive.com'

try:
    from neutron.settings.dev_local import *
except ImportError:
    pass
