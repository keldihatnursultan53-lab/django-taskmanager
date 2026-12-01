#!/bin/sh
set -e

echo "Миграцияларды орындау..."
python manage.py migrate --noinput

echo "Статикалық файлдарды жинау..."
python manage.py collectstatic --noinput

echo "Gunicorn іске қосылуда..."
exec gunicorn taskmanager.wsgi:application --bind 0.0.0.0:8000 --workers 3