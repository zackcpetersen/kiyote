#!/bin/sh

# run celery
celery -A kiyote worker -Q submits -c 2 -E

# run celery flower - TODO this may need it's own container
#celery -A kiyote flower --port=8888
