# Imagen de producción de la app SecureDev (versión corregida).
FROM python:3.15-slim

LABEL org.opencontainers.image.title="securedev-app" \
      org.opencontainers.image.description="App Flask corregida - EV3 OCY1102"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Usuario sin privilegios (no se ejecuta como root).
RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY gunicorn.conf.py .

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

# Servidor WSGI de producción (no el servidor de desarrollo de Flask).
CMD ["gunicorn", "-c", "gunicorn.conf.py", "app.web:app"]
