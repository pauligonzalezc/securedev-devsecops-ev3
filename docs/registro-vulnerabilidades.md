# Registro de vulnerabilidades y correcciones

Proyecto: SecureDev · Asignatura OCY1102 · Autora: Paulina González C. (Sección 020V)

## 1. Revisiones de seguridad realizadas

| # | Revisión | Fase SDLC | Herramienta / técnica | Etapa del pipeline | Evidencia |
|---|---|---|---|---|---|
| R1 | Revisión manual de código | Desarrollo | Code review guiado por OWASP Top 10 / CWE | (previa al commit) | Este documento |
| R2 | Pruebas unitarias de seguridad | Desarrollo / CI | pytest (30 casos con payloads maliciosos) | Pruebas unitarias | `reports/junit.xml` |
| R3 | Análisis estático (SAST) | CI | Bandit 1.8.6 | SAST - Bandit | `reports/bandit/*.json, *.html` |
| R4 | Análisis de composición (SCA) | CI | pip-audit 2.9.0 + Dependabot | SCA - pip-audit | `reports/sca/pip-audit.json`, SBOM |
| R5 | Análisis dinámico (DAST) | Pre-producción | OWASP ZAP full scan | DAST - OWASP ZAP | `reports/zap/*.html, *.json` |
| R6 | Hardening de contenedor | Despliegue | Dockerfile no-root, read-only, cap-drop | Build / Deploy | `Dockerfile`, `Jenkinsfile` |
| R7 | Monitorización continua | Operación | Prometheus + Grafana + alertas | Monitorización | Dashboard y `/alerts` |

## 2. Vulnerabilidades en el código proporcionado

| ID | Archivo original | Vulnerabilidad | CWE / OWASP | Severidad | Detectada por | Corrección (archivo) | Verificación |
|---|---|---|---|---|---|---|---|
| VULN-01 | `vulnerable_xss_flask.py` | XSS reflejado: `input` se inserta sin escapar en el HTML | CWE-79 / A03:2021 Injection | Alta | Revisión manual, **OWASP ZAP (regla 40012)**. Bandit **no** la detecta | `app/web.py` | `tests/test_web_xss.py`, ZAP sobre la app corregida |
| VULN-02 | `vulnerable_sql_injection.py` | SQL Injection: f-string en la consulta | CWE-89 / A03:2021 | Alta | Revisión manual, **Bandit B608** (Media) | `app/secure_sql.py` | `tests/test_secure_sql.py` |
| VULN-03 | `vulnerable_injection_command.py` | OS Command Injection: `os.system(input())` | CWE-78 / A03:2021 | Crítica | Revisión manual, **Bandit B605** (Alta) | `app/secure_command.py` | `tests/test_secure_command.py` |
| VULN-04 | `vulnerable_deserialization.py` | Deserialización insegura con `pickle.load` (RCE) y ruta sin validar | CWE-502, CWE-22 / A08:2021 | Crítica | Revisión manual, **Bandit B301** (Media) y **B403** (Baja) | `app/secure_deserialization.py` | `tests/test_secure_deserialization.py` |

### Detalle de las mitigaciones

**VULN-01 – XSS reflejado**
- Antes: `return f'<h1>{user_input}</h1>'`
- Después: `escape(user_input)` (MarkupSafe) convierte `<`, `>`, `"`, `'` y `&` en entidades HTML.
- Defensa en profundidad: CSP `default-src 'none'`, `X-Frame-Options: DENY`,
  `X-Content-Type-Options: nosniff`, COOP/CORP/COEP, `Cache-Control: no-store`;
  largo máximo de 100 caracteres; detección y registro de patrones de ataque
  (métrica `securedev_security_events_total`); servidor gunicorn en lugar del
  servidor de desarrollo; la cabecera `Server` no revela la versión.

**VULN-02 – SQL Injection**
- Antes: `f"SELECT * FROM users WHERE username = '{username}'"`
- Después: `conn.execute("SELECT id, username, email FROM users WHERE username = ?", (username,))`
- Además: lista blanca `^[A-Za-z0-9_.-]{1,32}$`, columnas explícitas (mínimo dato) y cierre garantizado de la conexión.

**VULN-03 – Command Injection**
- Antes: `os.system(command)` con el texto del usuario.
- Después: el usuario elige una **acción** (`fecha`, `usuario`, `directorio`, `sistema`)
  que se traduce a un comando fijo con ruta absoluta y se ejecuta con
  `subprocess.run([...], shell=False, timeout=5)`. Los metacaracteres `; && | $()` no se interpretan.

**VULN-04 – Deserialización insegura**
- Antes: `pickle.load(file)` sobre cualquier ruta indicada por el usuario.
- Después: `json.load` (formato de solo datos), ruta confinada a un directorio
  base (anti path traversal), solo extensión `.json`, tamaño máximo de 1 MB y
  validación de que el contenido sea un objeto.

## 3. Hallazgos residuales aceptados (código corregido)

| Hallazgo | Severidad | Justificación | Decisión |
|---|---|---|---|
| Bandit B404 – import de `subprocess` (`app/secure_command.py`) | Baja | Necesario para ejecutar las acciones permitidas | Riesgo aceptado |
| Bandit B603 – `subprocess` sin shell | Baja | Argumentos fijos de una lista blanca con `shell=False`: no hay entrada del usuario en el comando | Riesgo aceptado |

El quality gate (`bandit -r app -ll`) bloquea solo severidad Media o Alta.

## 4. Vulnerabilidades en dependencias (SCA)

pip-audit sobre el `requirements.txt` inicial detectó **19 vulnerabilidades en 4 paquetes**:

| Paquete | Versión inicial | N.º de vulnerabilidades | Versión corregida mínima | Versión tras la actualización |
|---|---|---|---|---|
| Flask | 2.2.2 | 2 | 3.1.3 | 3.1.3 |
| Werkzeug | 2.2.2 | 10 | 3.1.9 | 3.1.9 |
| Jinja2 | 3.1.2 | 5 | 3.1.6 | 3.1.6 |
| gunicorn | 21.2.0 | 2 | 22.0.0 | 23.0.0 |

El detalle por ID (PYSEC-…) queda en `reports/sca/pip-audit.json` y en `reports/trazabilidad.md` de cada build.
