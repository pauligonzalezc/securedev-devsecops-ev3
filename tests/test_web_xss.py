"""Pruebas de seguridad para VULN-01 (XSS reflejado)."""

import pytest

from app.web import MAX_INPUT_LEN, SECURITY_HEADERS, app


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    with app.test_client() as c:
        yield c


def test_entrada_normal_se_muestra(client):
    resp = client.get("/?input=Hola")
    assert resp.status_code == 200
    assert b"<h1>Hola</h1>" in resp.data


@pytest.mark.parametrize(
    "payload",
    [
        "<script>alert(1)</script>",
        "<img src=x onerror=alert(1)>",
        "<svg/onload=alert(1)>",
        "\"><script>alert(document.cookie)</script>",
    ],
)
def test_payload_xss_se_escapa(client, payload):
    resp = client.get("/", query_string={"input": payload})
    assert resp.status_code == 200
    body = resp.data.decode()
    assert "<script>" not in body
    assert "<img" not in body
    assert "<svg" not in body
    assert "&lt;" in body


def test_cabeceras_de_seguridad(client):
    resp = client.get("/")
    for header in SECURITY_HEADERS:
        assert header in resp.headers, f"Falta la cabecera {header}"
    assert "default-src 'none'" in resp.headers["Content-Security-Policy"]


def test_entrada_demasiado_larga_rechazada(client):
    resp = client.get("/", query_string={"input": "A" * (MAX_INPUT_LEN + 1)})
    assert resp.status_code == 400


def test_eventos_de_seguridad_en_metricas(client):
    client.get("/", query_string={"input": "<script>alert(1)</script>"})
    client.get("/", query_string={"input": "' OR '1'='1"})
    client.get("/ruta-que-no-existe")
    metrics = client.get("/metrics").data.decode()
    assert 'securedev_security_events_total{type="xss_attempt"}' in metrics
    assert 'securedev_security_events_total{type="sqli_attempt"}' in metrics
    assert 'securedev_security_events_total{type="recon_404"}' in metrics


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}
