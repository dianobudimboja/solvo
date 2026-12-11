FROM python:3.13-slim

# GeoDjango precisa das bibliotecas GDAL, GEOS e PROJ.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gdal-bin libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN SECRET_KEY=build python manage.py collectstatic --noinput

EXPOSE 8000
# Daphne serve HTTP e WebSocket (chat) no mesmo processo.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
