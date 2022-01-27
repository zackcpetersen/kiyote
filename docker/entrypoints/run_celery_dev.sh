#!/bin/sh

# run celery in DEBUG
celery -A neutron worker -Q "submits" -E -l DEBUG -n "neutron.submits"

# run flower manually in virtual env for now
# celery -A neutron flower --port=8888
