#!/bin/bash
set -euo pipefail

# =============================================================================
# ERP-8AMPERIOS (IGGA) - AWS EC2 Setup Script (Ubuntu 22.04 LTS)
# =============================================================================
# Uso no interactivo:
#   DOMAIN="18-119-163-26.sslip.io" DB_PASSWORD="..." DJANGO_SECRET_KEY="..." \
#   AWS_STORAGE_BUCKET_NAME="..." AWS_S3_REGION_NAME="us-east-2" \
#   sudo -E bash setup-aws.sh
# =============================================================================

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
log()  { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[✗]${NC} $1"; exit 1; }

REPO_URL="${REPO_URL:-https://github.com/alejandro8aperez/IGGA.git}"
GIT_BRANCH="${GIT_BRANCH:-main}"
DOMAIN="${DOMAIN:-}"
PUBLIC_IP="${PUBLIC_IP:-$(curl -s --max-time 3 http://169.254.169.254/latest/meta-data/public-ipv4 || true)}"
DB_NAME="${DB_NAME:-erp_8amperios}"
DB_USER="${DB_USER:-erp_user}"
DB_PASSWORD="${DB_PASSWORD:-$(openssl rand -hex 20)}"
DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-$(openssl rand -base64 48 | tr -d '\n/+=' | head -c 50)}"
AWS_STORAGE_BUCKET_NAME="${AWS_STORAGE_BUCKET_NAME:-}"
AWS_S3_REGION_NAME="${AWS_S3_REGION_NAME:-us-east-2}"

if [ -z "$DOMAIN" ]; then
    [ -n "$PUBLIC_IP" ] || err "DOMAIN o PUBLIC_IP requerido"
    DOMAIN="${PUBLIC_IP//./-}.sslip.io"
fi

log "Dominio configurado: ${DOMAIN}"

# --- 1. Swap 2GB (critico en t3.micro con 1GB RAM) ---
if ! swapon --show | grep -q '/swapfile'; then
    log "Creando archivo swap de 2GB..."
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# --- 2. Paquetes del sistema + Python 3.12 + Node.js 20 ---
export DEBIAN_FRONTEND=noninteractive
log "Instalando paquetes base..."
apt-get update -qq
apt-get install -y -qq software-properties-common curl wget git openssl rsync \
    postgresql postgresql-contrib libpq-dev nginx certbot python3-certbot-nginx \
    build-essential

if ! command -v python3.12 &>/dev/null; then
    log "Instalando Python 3.12 (deadsnakes PPA)..."
    add-apt-repository -y ppa:deadsnakes/ppa
    apt-get update -qq
    apt-get install -y -qq python3.12 python3.12-venv python3.12-dev
fi

if ! command -v node &>/dev/null; then
    log "Instalando Node.js 20..."
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
    apt-get install -y -qq nodejs
fi

# --- 3. PostgreSQL ---
log "Configurando PostgreSQL..."
systemctl enable --now postgresql
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};"

# --- 4. Usuario y repositorio GitHub ---
id -u erp &>/dev/null || useradd -r -s /bin/bash -d /opt/erp erp
mkdir -p /opt/erp/backend /opt/erp/frontend /var/log/erp

if [ ! -d /opt/erp/backend/.git ]; then
    log "Clonando ${REPO_URL} (${GIT_BRANCH})..."
    rm -rf /opt/erp/backend
    git clone --branch "${GIT_BRANCH}" "${REPO_URL}" /opt/erp/backend
else
    log "Actualizando repositorio existente..."
    git -C /opt/erp/backend fetch origin "${GIT_BRANCH}"
    git -C /opt/erp/backend checkout "${GIT_BRANCH}"
    git -C /opt/erp/backend pull origin "${GIT_BRANCH}"
fi
git config --system --add safe.directory /opt/erp/backend || true

# --- 5. Entorno virtual Python 3.12 ---
log "Configurando venv Python 3.12..."
if [ ! -d /opt/erp/backend/venv ]; then
    python3.12 -m venv /opt/erp/backend/venv
fi
source /opt/erp/backend/venv/bin/activate
pip install --upgrade pip -q
pip install -r /opt/erp/backend/requirements.txt -q
pip install gunicorn psycopg2-binary -q
deactivate

# --- 6. Archivo .env ---
if [ ! -f /opt/erp/.env ]; then
    log "Generando /opt/erp/.env..."
    USE_S3_VAL="False"
    [ -n "$AWS_STORAGE_BUCKET_NAME" ] && USE_S3_VAL="True"
    cat > /opt/erp/.env << EOF
SECRET_KEY=${DJANGO_SECRET_KEY}
DEBUG=False
ALLOWED_HOSTS=${DOMAIN},${PUBLIC_IP},localhost,127.0.0.1
CORS_ALLOW_ALL_ORIGINS=False
CORS_EXTRA_ORIGINS=https://${DOMAIN},http://${DOMAIN}
DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@localhost:5432/${DB_NAME}
USE_S3=${USE_S3_VAL}
AWS_STORAGE_BUCKET_NAME=${AWS_STORAGE_BUCKET_NAME}
AWS_S3_REGION_NAME=${AWS_S3_REGION_NAME}
USE_CLOUDINARY=False
EOF
    chmod 600 /opt/erp/.env
fi

# --- 7. Django static & migrate ---
log "Ejecutando collectstatic y migrate..."
cd /opt/erp/backend
set -a
source /opt/erp/.env
set +a
source venv/bin/activate
python manage.py collectstatic --no-input --clear | tail -1
python manage.py migrate --no-input | tail -5
deactivate

# --- 8. Build frontend React ---
log "Construyendo frontend React..."
cd /opt/erp/backend/frontend
npm install --silent
NODE_OPTIONS="--max-old-space-size=1536" VITE_API_URL="https://${DOMAIN}/api" npm run build
rm -rf /opt/erp/frontend/dist
cp -r dist /opt/erp/frontend/

# --- 9. Systemd Gunicorn ---
log "Configurando servicio erp-gunicorn..."
cp /opt/erp/backend/deploy/gunicorn.service /etc/systemd/system/erp-gunicorn.service
systemctl daemon-reload
systemctl enable erp-gunicorn
systemctl restart erp-gunicorn

# --- 10. Nginx (HTTP primero para certbot, luego HTTPS) ---
log "Configurando Nginx para ${DOMAIN}..."
cat > /etc/nginx/sites-available/erp << EOF
upstream django {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name ${DOMAIN} _;

    client_max_body_size 50M;

    location /static/ {
        alias /opt/erp/backend/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /media/ {
        alias /opt/erp/backend/media/;
        expires 7d;
    }

    location /api/ {
        proxy_pass http://django;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 120;
    }

    location /admin/ {
        proxy_pass http://django;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location / {
        root /opt/erp/frontend/dist;
        index index.html;
        try_files \$uri \$uri/ /index.html;
        expires -1;
        add_header Cache-Control "no-store, no-cache, must-revalidate";
    }
}
EOF
ln -sf /etc/nginx/sites-available/erp /etc/nginx/sites-enabled/erp
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable nginx
systemctl restart nginx

# --- 11. Permisos ---
chown -R erp:erp /opt/erp /var/log/erp
chmod 755 /opt/erp
chmod 600 /opt/erp/.env

# --- 12. SSL Let's Encrypt ---
log "Solicitando certificado SSL con Certbot para ${DOMAIN}..."
certbot --nginx -d "${DOMAIN}" --non-interactive --agree-tos --register-unsafely-without-email --redirect || \
    warn "Certbot no pudo emitir certificado ahora; puedes reintentar luego con: sudo certbot --nginx -d ${DOMAIN}"

log "Setup AWS completado: https://${DOMAIN}"
