from django.core.exceptions import ImproperlyConfigured

from kiyote.settings.base import *


def get_env_variable(var_name):
    try:
        return os.environ[var_name]
    except KeyError:
        error_msg = f"Set the {var_name} environment variable"
        raise ImproperlyConfigured(error_msg)


"""
Any settings that are wrapped in eval() should be set as boolean values.
They are returned as strings from the env, and anything other than an 
empty string will result in True, including 'False'

Any env variable with a `.split(" ")` should be a single string of hosts with a space between each.
For example: 'CORS_ORIGIN_WHITELIST=localhost 127.0.0.1'
"""

# Django settings
DEBUG = eval(get_env_variable('DEBUG'))
DEBUG_PORT = 8000  # used for billing app xero auth - set to your django port
ENV = get_env_variable('ENV')
SECRET_KEY = get_env_variable('SECRET_KEY')
CORS_ALLOWED_ORIGIN_REGEXES.append(get_env_variable('CORS_ALLOWED_ORIGIN_REGEXES'))
ALLOWED_HOSTS.append(get_env_variable('ALLOWED_HOSTS'))
SECURE_SSL_REDIRECT = eval(get_env_variable('SECURE_SSL_REDIRECT'))

# Database settings
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': get_env_variable('DB_NAME'),
        'USER': get_env_variable('DB_USER'),
        'PASSWORD': get_env_variable('DB_PASSWORD'),
        'HOST': get_env_variable('DB_HOST'),
        'PORT': get_env_variable('DB_PORT')
    }
}

# AWS settings
AWS_ACCESS_KEY_ID = get_env_variable('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = get_env_variable('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = get_env_variable('AWS_STORAGE_BUCKET_NAME')
AWS_DEFAULT_ACL = None
AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'
AWS_S3_OBJECT_PARAMETERS = {'CacheControl': 'max-age=86400'}
# s3 static settings

USE_S3 = eval(get_env_variable('USE_S3'))
if USE_S3:
    STATIC_LOCATION = 'static'
    STATIC_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/{STATIC_LOCATION}/'
    STATICFILES_STORAGE = get_env_variable('STATICFILES_STORAGE')
    # s3 public media settings
    PUBLIC_MEDIA_LOCATION = 'media'
    MEDIA_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/{PUBLIC_MEDIA_LOCATION}/'
    DEFAULT_FILE_STORAGE = get_env_variable('DEFAULT_FILE_STORAGE')

# Celery settings
REDIS_HOST = get_env_variable('REDIS_HOST')
CELERY_BROKER_URL = get_env_variable('CELERY_BROKER_URL')
CELERY_RESULT_BACKEND = get_env_variable('CELERY_RESULT_BACKEND')
CELERY_TASK_ALWAYS_EAGER = eval(get_env_variable('CELERY_TASK_ALWAYS_EAGER'))

# Elasticsearch
USE_ELASTIC = eval(get_env_variable('USE_ELASTIC'))
ELASTICSEARCH_DSL_AUTOSYNC = USE_ELASTIC
# ELASTIC_SEARCH_URL = get_env_variable('ELASTIC_SEARCH_URL')
# ELASTICSEARCH_DSL = {
#     'default': {
#         'hosts': ELASTIC_SEARCH_URL
#     },
# }
# TODO testing this out
if ENV in ['staging', 'production']:
    ELASTICSEARCH_DSL = {
        'default': {
            'hosts': ELASTIC_SEARCH_URL,
            'timeout': 10,
            'port': 443,
            'use_ssl': True
        },
    }
    ELASTIC_SEARCH_URL = [{'host': ELASTIC_SEARCH_URL, 'port': 443, 'use_ssl': True}]

# Email Settings
EMAIL_HOST = get_env_variable('EMAIL_HOST')
EMAIL_PORT = get_env_variable('EMAIL_PORT')
EMAIL_HOST_USER = get_env_variable('EMAIL_HOST_USER')
EMAIL_USE_TLS = eval(get_env_variable('EMAIL_USE_TLS'))
DEFAULT_FROM_EMAIL = get_env_variable('DEFAULT_FROM_EMAIL')
EMAIL_HOST_PASSWORD = get_env_variable('EMAIL_HOST_PASSWORD')


