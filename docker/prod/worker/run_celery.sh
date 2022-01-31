#!/bin/sh

# run celery
celery -A neutron worker -Q submits -c 2 -E
