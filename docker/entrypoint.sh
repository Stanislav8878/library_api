#!/usr/bin/env sh
set -e

# ✅ Если контейнеру передали команду — выполняем её и выходим.
# Например: docker compose run --rm api python manage.py migrate
if [ "$#" -gt 0 ]; then
  exec "$@"
fi

echo "==> Running migrations..."
python manage.py migrate --noinput

echo "==> Collecting static (optional)..."
python manage.py collectstatic --noinput || true

echo "==> Starting server..."
if [ "$DJANGO_DEBUG" = "1" ]; then
  exec python manage.py runserver 0.0.0.0:8000
else
  exec gunicorn -c /app/docker/gunicorn.conf.py library_api.wsgi:application
fi