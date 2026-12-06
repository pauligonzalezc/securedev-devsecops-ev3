"""Versión corregida de ``vulnerable/vulnerable_injection_command.py``.

VULN-03 (CWE-78, OS Command Injection) - Mitigaciones aplicadas:
  1. Se elimina ``os.system`` (que invoca una shell).
  2. Lista blanca: el usuario elige una ACCIÓN, no escribe un comando.
     Cada acción se traduce a un comando fijo con ruta absoluta.
  3. ``subprocess.run`` con lista de argumentos y ``shell=False``: los
     metacaracteres (``;``, ``&&``, ``|``, ``$()``) no se interpretan.
  4. Límite de tiempo (timeout) para evitar bloqueos.
"""

import subprocess

ALLOWED_COMMANDS = {
    "fecha": ["/bin/date"],
    "usuario": ["/usr/bin/whoami"],
    "directorio": ["/bin/pwd"],
    "sistema": ["/usr/bin/uname", "-s"],
}


class CommandNotAllowedError(ValueError):
    """La acción solicitada no está en la lista blanca."""


def run_command(action: str) -> str:
    key = action.strip().lower() if isinstance(action, str) else ""
    if key not in ALLOWED_COMMANDS:
        raise CommandNotAllowedError(
            f"Acción no permitida. Opciones: {', '.join(sorted(ALLOWED_COMMANDS))}"
        )
    result = subprocess.run(
        ALLOWED_COMMANDS[key],
        shell=False,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return result.stdout


def main() -> None:
    action = input(f"Acción ({', '.join(sorted(ALLOWED_COMMANDS))}): ")
    try:
        print(run_command(action))
    except CommandNotAllowedError as exc:
        print(f"Error: {exc}")


if __name__ == "__main__":
    main()
