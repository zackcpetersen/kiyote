from neutron.settings.base import *  # TODO update to base

SECRET_KEY = os.environ.get('SECRET_KEY')
DEBUG = eval(os.environ.get('DEBUG', 'False'))

# 'DJANGO_ALLOWED_HOSTS' should be a single string of hosts with a space between each.
# For example: 'DJANGO_ALLOWED_HOSTS=localhost 127.0.0.1 [::1]'
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", '127.0.0.1').split(" ")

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

CORS_ORIGIN_WHITELIST = [
    'http://localhost:8080',
    'http://0.0.0.0:8080'
]

CELERY_BROKER_URL = os.environ.get('REDIS_HOST', 'redis://localhost:6379')
CELERY_RESULT_BACKEND = os.environ.get('REDIS_HOST', 'redis://localhost:6379')

INTERNAL_IPS = ['127.0.0.1']

USE_ELASTIC = False

# Email Settings
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_HOST_USER = 'dev@neutroninteractive.com'
EMAIL_HOST_PASSWORD = 'p4c0t4c0'
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = 'dev@neutroninteractive.com'
