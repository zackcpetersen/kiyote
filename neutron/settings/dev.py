from .base import *

DEBUG = True
DEBUG_PORT = 6969

INSTALLED_APPS += [
    'debug_toolbar'
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware'
]

DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': os.environ.get('DB_NAME', 'neutron'),
        'USER': os.environ.get('DB_USER', 'neutron'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'neutron'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5436')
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

USE_ELASTIC = False

# CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOWED_ORIGIN_REGEXES.append('^http://*.com$')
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
