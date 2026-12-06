"""Aplicación web SecureDev.

Versión corregida de ``vulnerable/vulnerable_xss_flask.py``.

VULN-01 (CWE-79, XSS reflejado) - Mitigaciones aplicadas:
  1. Codificación de salida: la entrada del usuario se escapa con
     ``markupsafe.escape`` antes de insertarla en el HTML.
  2. Validación de entrada: largo máximo y detección de patrones maliciosos.
  3. Cabeceras de seguridad (CSP, X-Frame-Options, nosniff, etc.).
  4. Registro y métricas de eventos de seguridad para la monitorización
     (Prometheus + Grafana).
"""

import logging
import re
import time

from flask import Flask, Response, g, jsonify, request
from markupsafe import escape
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
security_log = logging.getLogger("securedev.security")

MAX_INPUT_LEN = 100

# Patrones usados solo para DETECTAR y registrar ataques. La protección real
# contra XSS es el escapado de salida, no esta lista.
XSS_PATTERN = re.compile(
    r"<\s*script|<[^>]*\bon\w+\s*=|javascript\s*:|<\s*(iframe|img|svg|object|embed)\b",
    re.IGNORECASE,
)
SQLI_PATTERN = re.compile(
    r"('\s*(or|and)\s+'?\d*'?\s*=|union\s+select|--\s*$|;\s*drop\s+table|'\s*--)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Métricas Prometheus
# ---------------------------------------------------------------------------
REQUESTS = Counter(
    "securedev_http_requests_total",
    "Peticiones HTTP recibidas",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "securedev_http_request_duration_seconds",
    "Latencia de las peticiones HTTP",
    ["endpoint"],
)
SECURITY_EVENTS = Counter(
    "securedev_security_events_total",
    "Eventos de seguridad detectados por la aplicación",
    ["type"],
)

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'self'; img-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cache-Control": "no-store",
}


def _safe_for_log(value: str, limit: int = 120) -> str:
    """Evita inyección en logs (CWE-117): repr() neutraliza saltos de línea."""
    return repr(value[:limit])


def record_security_event(event_type: str, value: str = "") -> None:
    SECURITY_EVENTS.labels(type=event_type).inc()
    security_log.warning(
        "evento=%s ip=%s ruta=%s valor=%s",
        event_type,
        request.remote_addr,
        request.path,
        _safe_for_log(value),
    )


def _endpoint_label() -> str:
    # Se usa la regla de ruta (no la URL) para no disparar la cardinalidad
    # de las métricas cuando un escáner prueba miles de rutas.
    return request.url_rule.rule if request.url_rule else "no_encontrado"


@app.before_request
def _start_timer():
    g.start_time = time.perf_counter()


@app.after_request
def _after(response):
    for header, value in SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    endpoint = _endpoint_label()
    REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
    if hasattr(g, "start_time"):
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start_time)
    return response


@app.route("/")
def index():
    user_input = request.args.get("input", "")

    if len(user_input) > MAX_INPUT_LEN:
        record_security_event("input_too_long", user_input)
        return Response("Entrada demasiado larga", status=400, mimetype="text/plain")

    if XSS_PATTERN.search(user_input):
        record_security_event("xss_attempt", user_input)
    if SQLI_PATTERN.search(user_input):
        record_security_event("sqli_attempt", user_input)

    # CORRECCIÓN: la entrada se escapa antes de insertarla en el HTML.
    html = (
        "<!DOCTYPE html><html lang=\"es\"><head><meta charset=\"utf-8\">"
        "<title>SecureDev</title></head><body>"
        f"<h1>{escape(user_input)}</h1>"
        "</body></html>"
    )
    return Response(html, mimetype="text/html")


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.errorhandler(404)
def not_found(_error):
    # Muchas rutas inexistentes en poco tiempo indican reconocimiento/escaneo.
    record_security_event("recon_404", request.path)
    return Response("No encontrado", status=404, mimetype="text/plain")


if __name__ == "__main__":
    # Solo para desarrollo local; en producción se usa gunicorn (ver Dockerfile).
    app.run(host="127.0.0.1", port=8000, debug=False)
