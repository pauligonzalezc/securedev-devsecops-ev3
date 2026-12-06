"""Versión corregida de ``vulnerable/vulnerable_sql_injection.py``.

VULN-02 (CWE-89, SQL Injection) - Mitigaciones aplicadas:
  1. Consulta parametrizada (placeholder ``?``): el motor trata el valor
     como dato, nunca como parte del SQL.
  2. Validación de entrada por lista blanca (regex de nombre de usuario).
  3. Mínimo privilegio de datos: se seleccionan columnas explícitas, no ``*``.
  4. La conexión se cierra siempre (``closing``), incluso si hay errores.
"""

import os
import re
import sqlite3
from contextlib import closing

DB_PATH = os.environ.get("SECUREDEV_DB", "users.db")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")


class InvalidUsernameError(ValueError):
    """El nombre de usuario no cumple el formato permitido."""


def validate_username(username: str) -> str:
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise InvalidUsernameError("Nombre de usuario inválido")
    return username


def get_user_info(username: str, db_path: str = DB_PATH):
    username = validate_username(username)
    with closing(sqlite3.connect(db_path)) as conn:
        cursor = conn.execute(
            "SELECT id, username, email FROM users WHERE username = ?",
            (username,),
        )
        return cursor.fetchall()


def init_demo_db(db_path: str = DB_PATH) -> None:
    """Crea una base de datos de demostración (solo laboratorio)."""
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, email TEXT)"
        )
        conn.executemany(
            "INSERT OR IGNORE INTO users (username, email) VALUES (?, ?)",
            [("alice", "alice@securedev.local"), ("bob", "bob@securedev.local")],
        )
        conn.commit()


def main() -> None:
    init_demo_db()
    username = input("Enter username: ")
    try:
        print(get_user_info(username))
    except InvalidUsernameError as exc:
        print(f"Error: {exc}")


if __name__ == "__main__":
    main()
