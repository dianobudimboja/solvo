#!/bin/sh
# Arranque em produção (Render) e no Docker local.
# 1. aplica migrações; 2. garante o catálogo de serviços (idempotente);
# 3. cria o administrador se DJANGO_SUPERUSER_PHONE estiver definido;
# 4. arranca o Daphne na porta que a plataforma indicar ($PORT).
set -e
python manage.py migrate --noinput
python manage.py seed_categories
python manage.py ensure_admin
if [ "$SEED_DEMO" = "true" ]; then
  # Só para testes: prestadores de demonstração (exige DEBUG=True).
  python manage.py seed_demo
fi
exec daphne -b 0.0.0.0 -p "${PORT:-8000}" --proxy-headers config.asgi:application
