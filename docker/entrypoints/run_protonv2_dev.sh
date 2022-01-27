#!/bin/sh

# run migrations and start local server
python manage.py migrate_schemas
python manage.py create_org
python manage.py db_restore
python manage.py collectstatic --noinput
python manage.py runserver 0.0.0.0:8000

exec "$@"
