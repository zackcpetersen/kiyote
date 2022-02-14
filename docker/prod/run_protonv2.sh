#!/bin/sh

# Migrate
python manage.py migrate_schemas
python manage.py collectstatic --noinput
python manage.py create_org
python manage.py db_restore

# Start gunicorn server at port 8000
# To watch for code changes, pass the --reload flag to the command
gunicorn neutron.wsgi:application -b 0.0.0.0:8000
