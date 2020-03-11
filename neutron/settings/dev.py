from .base import *

DEBUG = True

INSTALLED_APPS += [
    'debug_toolbar'
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware'
]

try:
    from neutron.settings.dev_local import *
except ImportError:
    pass
