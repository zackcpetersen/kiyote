#!/bin/sh

# For dev use only
if [ "$DATABASE" = "postgres" ]
then
    echo "Waiting for postgres..."

    while ! nc -z $DB_HOST $DB_PORT; do
      sleep 0.1
    done

    echo "PostgreSQL started"

    # run migrations and start local server
    python manage.py migrate_schemas
    python manage.py create_org
#    python manage.py db_restore
    python manage.py collectstatic --noinput
    python manage.py runserver 0.0.0.0:8000
fi

exec "$@"
