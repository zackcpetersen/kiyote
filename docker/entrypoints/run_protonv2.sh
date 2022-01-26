#!/bin/sh

# Migrate
python manage.py migrate_schemas
python manage.py collectstatic --noinput

if [ "$ENV" = "staging" ]
then
  python manage.py create_org
  python manage.py db_restore
fi

# Start gunicorn server at port 8000
# To watch for code changes, pass the --reload flag to the command
gunicorn neutron.wsgi:application -b 0.0.0.0:8000
