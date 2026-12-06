"""Pruebas de seguridad para VULN-02 (SQL Injection)."""

import pytest

from app.secure_sql import InvalidUsernameError, get_user_info, init_demo_db


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "users.db")
    init_demo_db(path)
    return path


def test_usuario_valido(db):
    rows = get_user_info("alice", db)
    assert len(rows) == 1
    assert rows[0][1] == "alice"


def test_usuario_inexistente(db):
    assert get_user_info("mallory", db) == []


@pytest.mark.parametrize(
    "payload",
    [
        "' OR '1'='1",
        "alice' --",
        "x'; DROP TABLE users; --",
        "' UNION SELECT 1,2,3 --",
        "",
    ],
)
def test_payload_sqli_rechazado(db, payload):
    with pytest.raises(InvalidUsernameError):
        get_user_info(payload, db)
    # La tabla sigue intacta tras el intento.
    assert len(get_user_info("bob", db)) == 1
