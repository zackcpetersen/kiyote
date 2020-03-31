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
]

DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'neutron',
        'USER': 'neutron',
        'PASSWORD': 'neutron',
        'HOST': 'localhost',
        'PORT': '5432'
    }
}

try:
    from neutron.settings.dev_local import *
except ImportError:
    pass
