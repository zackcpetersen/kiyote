#!/bin/sh

# run celery
celery -A neutron worker -Q submits -c 2 -E

# run celery flower - TODO this may need it's own container
#celery -A neutron flower --port=8888
