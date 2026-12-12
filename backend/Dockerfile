FROM python:3.13-slim

# Espelho Debian. Por omissão usamos deb.debian.org por HTTPS: em várias redes
# angolanas o HTTP (porta 80) para a CDN do Debian falha por timeout, enquanto
# o HTTPS (443) passa. Para outro espelho (tem de ter também debian-security):
#   docker compose build --build-arg DEBIAN_MIRROR=https://outro.espelho
ARG DEBIAN_MIRROR=https://deb.debian.org

# GeoDjango precisa das bibliotecas GDAL, GEOS e PROJ.
RUN sed -i "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=5 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 update \
    && apt-get -o Acquire::Retries=5 install -y --no-install-recommends gdal-bin libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DEFAULT_TIMEOUT=120
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 -r requirements.txt
COPY . .
RUN SECRET_KEY=build python manage.py collectstatic --noinput

EXPOSE 8000
# Daphne serve HTTP e WebSocket (chat) no mesmo processo.
# start.sh: migrações + catálogo + Daphne na porta $PORT (Render usa 10000).
RUN chmod +x start.sh
CMD ["sh", "./start.sh"]
