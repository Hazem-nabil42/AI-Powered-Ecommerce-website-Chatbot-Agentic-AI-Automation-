#!/bin/sh

# تم حذف pip install من هنا لأننا وضعناها في الـ Dockerfile

if [ "$DATABASE" = "postgres" ]; then
    echo "Waiting for postgres..."
    until python -c "
import psycopg2
try:
    conn = psycopg2.connect(host='$DB_HOST', port='$DB_PORT', user='$DB_USER', password='$DB_PASSWORD', dbname='$DB_NAME')
    conn.close()
except Exception:
    exit(1)
" 2>/dev/null; do
      echo "Postgres is not ready yet..."
      sleep 1
    done
    echo "PostgreSQL ready"
fi

# التعديل الجوهري: المهاجرة والبذر يعملان فقط في الـ backend
# نكتشف ذلك عن طريق فحص الأمر المرسل للحاوية
if echo "$@" | grep -qE "manage.py runserver|gunicorn"; then
    echo "Running DB Migrations and Seeding..."
    python manage.py migrate --noinput
    python manage.py seed_categories
    
    echo "Collecting static files..."
    python manage.py collectstatic --noinput
fi

exec "$@"