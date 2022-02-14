from neutron.settings.docker import *

INTERNAL_IPS = ['127.0.0.1', 'localhost', '0.0.0.0']
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
