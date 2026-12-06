#!/usr/bin/env bash
# Genera tráfico de ataque SIMULADO contra la app SecureDev LOCAL para
# comprobar que la monitorización (Prometheus + Grafana) detecta incidentes.
# Uso exclusivamente académico y solo contra localhost.
set -euo pipefail

TARGET="${1:-http://localhost:8000}"
case "$TARGET" in
  http://localhost*|http://127.0.0.1*) ;;
  *) echo "Por seguridad este script solo funciona contra localhost"; exit 1 ;;
esac

req() { curl -s -o /dev/null -w "%{http_code} " "$@"; }

echo "[1/5] Tráfico normal"
for i in $(seq 1 20); do req "$TARGET/?input=hola$i"; done; echo

echo "[2/5] Intentos de XSS"
for p in "<script>alert(1)</script>" "<img src=x onerror=alert(1)>" \
         "<svg/onload=alert(1)>" "javascript:alert(document.cookie)" \
         "\"><iframe src=//evil.example>"; do
  req -G --data-urlencode "input=$p" "$TARGET/"
done; echo

echo "[3/5] Intentos de SQL Injection"
for p in "' OR '1'='1" "admin' --" "1 UNION SELECT username FROM users" "x'; DROP TABLE users; --"; do
  req -G --data-urlencode "input=$p" "$TARGET/"
done; echo

echo "[4/5] Reconocimiento (rutas inexistentes)"
for r in 1 2 3; do
  for path in admin .env .git/config wp-login.php phpmyadmin backup.zip config.php server-status api/v1/users login; do
    req "$TARGET/$path"
  done
done; echo

echo "[5/5] Entrada sobredimensionada"
req -G --data-urlencode "input=$(printf 'A%.0s' $(seq 1 500))" "$TARGET/"; echo

echo
echo "Listo. Revisa Grafana (http://localhost:3000) y las alertas en Prometheus (http://localhost:9090/alerts)."
