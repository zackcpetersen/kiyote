#!/bin/sh

# run celery flower
celery -A neutron flower --port=8888
