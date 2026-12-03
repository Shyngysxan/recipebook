#!/bin/sh
set -eu

python manage.py check
python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${RECIPEBOOK_DEPLOY_INIT:-0}" = "1" ]; then
    python manage.py setup_roles --groups-only
    python manage.py seed_demo_recipes
fi

if [ -n "${RECIPEBOOK_ADMIN_USERNAME:-}${RECIPEBOOK_ADMIN_PASSWORD:-}" ]; then
    python manage.py bootstrap_admin
fi

exec gunicorn recipebook.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_CONCURRENCY:-2}" --no-control-socket --access-logfile - --error-logfile -
