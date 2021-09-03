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
        'HOST': 'localhost',
        'PORT': '5436'
    }
}

INTERNAL_IPS = ['127.0.0.1']

CELERY_BROKER_URL = 'redis://localhost:6379'
CELERY_TASK_ALWAYS_EAGER = False

# Comment out settings below to switch out of DB admin to handle tasks
CELERY_RESULT_BACKEND = 'redis://localhost:6379'
# CELERY_RESULT_BACKEND = 'django-db'
CELERY_CACHE_BACKEND = 'django-cache'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

CELERY_TASK_ROUTES = {
    'leads.stages.TestEmailStage.process': {'queue': 'submits'},
    'leads.stages.CapStage.process': {'queue': 'submits'},
    'leads.stages.ChannelStage.process': {'queue': 'submits'},
    'leads.stages.DeliveryStage.process': {'queue': 'submits'},
    'leads.stages.DuplicateStage.process': {'queue': 'submits'},
    'leads.stages.FormStage.process': {'queue': 'submits'},
    'leads.stages.GeoStage.process': {'queue': 'submits'},
    'leads.stages.GroupStage.process': {'queue': 'submits'},
    'leads.stages.PingBackStage.process': {'queue': 'submits'},
    'leads.stages.RevenueStage.process': {'queue': 'submits'},
    'leads.stages.SuppressionStage.process': {'queue': 'submits'},
}


USE_ELASTIC = False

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
