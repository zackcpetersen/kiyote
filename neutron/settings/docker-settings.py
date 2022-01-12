from neutron.settings.dev import *  # TODO update to base

SECRET_KEY = os.environ.get('SECRET_KEY')
DEBUG = os.environ.get('DEBUG', False)

# 'DJANGO_ALLOWED_HOSTS' should be a single string of hosts with a space between each.
# For example: 'DJANGO_ALLOWED_HOSTS=localhost 127.0.0.1 [::1]'
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", '127.0.0.1').split(" ")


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
