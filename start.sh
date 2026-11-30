#!/bin/bash
set -e

echo "🚀 Iniciando ERP 8AMPERIOS..."

# Aplicar migraciones al arrancar (si no se aplicaron en el build)
echo "🗄️  Aplicando migraciones pendientes..."
python manage.py migrate usuarios --fake 2>/dev/null || true
python manage.py migrate --no-input 2>/dev/null || echo "⚠️  Migraciones fallaron — continuando de todas formas"

echo "▶️  Iniciando Gunicorn..."
exec gunicorn erp_core.wsgi:application \
    --bind 0.0.0.0:$PORT \
    --workers 2 \
    --timeout 120 \
    --log-level info \
    --access-logfile - \
    --error-logfile -
