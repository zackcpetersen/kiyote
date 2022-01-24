from django.core.exceptions import ImproperlyConfigured

from neutron.settings.base import *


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
"""

# Django settings
DEBUG = eval(get_env_variable('DEBUG'))
ENV = get_env_variable('ENV')
SECRET_KEY = get_env_variable('SECRET_KEY')
# 'DJANGO_ALLOWED_HOSTS' should be a single string of hosts with a space between each.
# For example: 'DJANGO_ALLOWED_HOSTS=localhost 127.0.0.1 [::1]'
ALLOWED_HOSTS = get_env_variable('DJANGO_ALLOWED_HOSTS').split(" ")
CORS_ORIGIN_ALLOW_ALL = eval(get_env_variable('CORS_ORIGIN_ALLOW_ALL'))
CORS_ORIGIN_WHITELIST = get_env_variable('CORS_ORIGIN_WHITELIST').split(" ")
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
DEFAULT_FILE_STORAGE = get_env_variable('DEFAULT_FILE_STORAGE')

# Celery settings
REDIS_HOST = get_env_variable('REDIS_HOST')
CELERY_BROKER_URL = get_env_variable('CELERY_BROKER_URL')
CELERY_RESULT_BACKEND = get_env_variable('CELERY_RESULT_BACKEND')
CELERY_TASK_ALWAYS_EAGER = eval(get_env_variable('CELERY_TASK_ALWAYS_EAGER'))

# Elasticsearch
USE_ELASTIC = eval(get_env_variable('USE_ELASTIC'))
ELASTIC_SEARCH_URL = get_env_variable('ELASTIC_SEARCH_URL')

# Email Settings
EMAIL_HOST_PASSWORD = get_env_variable('EMAIL_HOST_PASSWORD')
