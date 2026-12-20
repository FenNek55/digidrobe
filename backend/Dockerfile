FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libjpeg62-turbo \
        zlib1g \
        libwebp7 \
        libpng16-16 \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid 1000 digidrobe \
    && useradd --uid 1000 --gid 1000 --no-create-home --shell /usr/sbin/nologin digidrobe

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=1000:1000 app ./app

RUN mkdir -p /data/db /data/uploads/wardrobe /data/uploads/physique /data/generated \
    && chown -R 1000:1000 /app /data \
    && chmod 700 /data /data/db /data/uploads /data/uploads/wardrobe /data/uploads/physique /data/generated

USER 1000:1000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
