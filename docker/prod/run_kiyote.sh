#!/bin/sh

# Migrate
python manage.py migrate_schemas
python manage.py collectstatic --noinput
#python manage.py create_org
python manage.py db_restore
#python manage.py upload_leads  # TODO only run this once
#python manage.py index_orgs

# Start gunicorn server at port 8000
# To watch for code changes, pass the --reload flag to the command
# workers determined by (2 x $num_cores) + 1 -- docker tasks currently has 1024 cpu (1 core) -- (2 x 1) + 1 = 3
gunicorn kiyote.wsgi:application -w 3 -b 0.0.0.0:8000
