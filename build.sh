#!/bin/bash
set -e

echo "🔧 Instalando dependencias…"
pip install -r requirements.txt

echo "📦 Preparando archivos estáticos…"
python manage.py collectstatic --no-input

echo "🗄️  Verificando conexión a base de datos..."
# Solo intentar migraciones si la DB está disponible
if python -c "
import os, sys, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'erp_core.settings')
django.setup()
from django.db import connection
try:
    connection.ensure_connection()
    print('DB_OK')
    sys.exit(0)
except Exception as e:
    print(f'DB_FAIL: {e}')
    sys.exit(1)
" 2>&1; then
    echo "✅ Base de datos disponible — aplicando migraciones..."
    python manage.py migrate usuarios --fake 2>/dev/null || true
    python manage.py migrate --no-input
    echo "✅ Migraciones completadas"
else
    echo "⚠️  Base de datos no disponible durante el build — omitiendo migraciones"
    echo "   Las migraciones se aplicarán en el primer arranque del servidor"
fi

echo "✅ Build completado"
