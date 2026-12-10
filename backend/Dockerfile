# API Flask (US_B020, ADR-0002). Servida pelo gunicorn; o Nginx do serviço web encaminha /api.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY wsgi.py .

# Ficheiros multimédia num volume partilhado com o Nginx (ADR-0004).
RUN useradd --system --uid 10001 api \
    && mkdir -p /srv/uploads \
    && chown api /srv/uploads
USER api

EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/v1/health')"

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--preload", "--access-logfile", "-", "wsgi:app"]
