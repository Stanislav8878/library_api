#!/usr/bin/env sh
set -e

echo "==> Running migrations..."
python manage.py migrate --noinput

echo "==> Collecting static (optional)..."
python manage.py collectstatic --noinput || true

echo "==> Starting server..."
# Dev-friendly default: run Django server
# For production use gunicorn command below (see README)
if [ "$DJANGO_DEBUG" = "1" ]; then
  python manage.py runserver 0.0.0.0:8000
else
  gunicorn -c /app/docker/gunicorn.conf.py library_api.wsgi:application
fi