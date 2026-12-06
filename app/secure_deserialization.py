"""Versión corregida de ``vulnerable/vulnerable_deserialization.py``.

VULN-04 (CWE-502, Deserialización insegura) - Mitigaciones aplicadas:
  1. Se reemplaza ``pickle`` (que puede ejecutar código al cargar) por JSON,
     un formato de solo datos.
  2. Prevención de path traversal (CWE-22): el archivo debe estar dentro de
     un directorio base permitido.
  3. Solo se aceptan archivos ``.json`` y de tamaño acotado (anti-DoS).
  4. Validación de la estructura: se espera un objeto JSON (dict).
"""

import json
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("SECUREDEV_DATA_DIR", "data"))
MAX_BYTES = 1_000_000
ALLOWED_SUFFIXES = {".json"}


class UnsafeFileError(ValueError):
    """El archivo solicitado no cumple las reglas de seguridad."""


def _resolve_safe_path(file_path: str, base_dir: Path) -> Path:
    base = Path(base_dir).resolve()
    path = (base / file_path).resolve()
    if path != base and base not in path.parents:
        raise UnsafeFileError("Ruta fuera del directorio permitido")
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise UnsafeFileError("Solo se permiten archivos .json")
    if not path.is_file():
        raise FileNotFoundError("El archivo no existe")
    if path.stat().st_size > MAX_BYTES:
        raise UnsafeFileError("Archivo demasiado grande")
    return path


def load_data(file_path: str, base_dir: Path = DATA_DIR) -> dict:
    path = _resolve_safe_path(file_path, base_dir)
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise UnsafeFileError("Se esperaba un objeto JSON")
    return data


def main() -> None:
    file_path = input(f"Archivo .json dentro de '{DATA_DIR}': ")
    try:
        print(load_data(file_path))
    except (UnsafeFileError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}")


if __name__ == "__main__":
    main()
