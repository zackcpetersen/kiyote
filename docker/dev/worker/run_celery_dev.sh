#!/bin/sh

# run celery in DEBUG
celery -A kiyote worker -Q "submits" -E -l DEBUG -n "kiyote.submits"

# run flower manually in virtual env for now
# celery -A kiyote flower --port=8888
