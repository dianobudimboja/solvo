#!/bin/sh
# Arranque em produção (Render) e no Docker local.
# 1. aplica migrações; 2. garante o catálogo de serviços (idempotente);
# 3. arranca o Daphne na porta que a plataforma indicar ($PORT).
set -e
python manage.py migrate --noinput
python manage.py seed_categories
if [ "$SEED_DEMO" = "true" ]; then
  # Só para testes: prestadores de demonstração (exige DEBUG=True).
  python manage.py seed_demo
fi
exec daphne -b 0.0.0.0 -p "${PORT:-8000}" --proxy-headers config.asgi:application
