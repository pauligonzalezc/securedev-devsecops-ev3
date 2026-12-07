# Registro de vulnerabilidades y correcciones

Proyecto: SecureDev · Asignatura OCY1102 · Autora: Paulina González C. (Sección 020V)

**Alcance:** según las indicaciones de la evaluación se trabaja **una** de las cuatro
muestras de código vulnerable entregadas: `vulnerable_xss_flask.py` (XSS reflejado).
Se eligió porque es la única aplicación web, lo que permite aplicar sobre ella todo el
ciclo DevSecOps: despliegue, escaneo dinámico con OWASP ZAP y monitorización con Grafana.

## 1. Revisiones de seguridad realizadas

| # | Revisión | Fase SDLC | Herramienta / técnica | Etapa del pipeline | Evidencia |
|---|---|---|---|---|---|
| R1 | Revisión manual de código | Desarrollo | Code review guiado por OWASP Top 10 / CWE | (previa al commit) | Este documento |
| R2 | Pruebas unitarias de seguridad | Desarrollo / CI | pytest (9 casos, 4 con payloads XSS) | Pruebas unitarias | `reports/junit.xml` |
| R3 | Análisis estático (SAST) | CI | Bandit 1.9.4 | SAST - Bandit | `reports/bandit/*.json, *.html` |
| R4 | Análisis de composición (SCA) | CI | pip-audit 2.10.1 + Dependabot | SCA - pip-audit | `reports/sca/pip-audit.json`, SBOM |
| R5 | Análisis dinámico (DAST) | Pre-producción | OWASP ZAP full scan | DAST - OWASP ZAP | `reports/zap/*.html, *.json` |
| R6 | Hardening de contenedor | Despliegue | Dockerfile no-root, read-only, cap-drop | Build / Deploy | `Dockerfile`, `Jenkinsfile` |
| R7 | Monitorización continua | Operación | Prometheus + Grafana + alertas | Monitorización | Dashboard y `/alerts` |

## 2. Vulnerabilidad del código proporcionado

| ID | Archivo original | Vulnerabilidad | CWE / OWASP | Severidad | Detectada por | Corrección | Verificación |
|---|---|---|---|---|---|---|---|
| VULN-01 | `vulnerable_xss_flask.py` | XSS reflejado: el parámetro `input` se inserta sin escapar en el HTML | CWE-79 / A03:2021 Injection | Alta | Revisión manual y **OWASP ZAP (regla 40012)**. Bandit **no** la detecta (0 hallazgos) | `app/web.py` | `tests/test_web_xss.py`, ZAP sobre la app corregida |
| CFG-01 | `vulnerable_xss_flask.py` | Sin cabeceras de seguridad y con el servidor de desarrollo de Flask expuesto | CWE-693 / A05:2021 Security Misconfiguration | Media | OWASP ZAP | `app/web.py`, `gunicorn.conf.py` | `test_cabeceras_de_seguridad`, ZAP |

### Detalle de la mitigación

- Antes: `return f'<h1>{user_input}</h1>'`
- Después: `escape(user_input)` (MarkupSafe) convierte `<`, `>`, `"`, `'` y `&` en entidades HTML.
  El navegador muestra el payload como texto y no lo ejecuta.
- Defensa en profundidad:
  - CSP `default-src 'none'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
    COOP/CORP/COEP y `Cache-Control: no-store`.
  - Largo máximo de 100 caracteres (HTTP 400).
  - Detección y registro de patrones de ataque (métrica `securedev_security_events_total`
    y logs protegidos contra inyección, CWE-117).
  - gunicorn en lugar del servidor de desarrollo; la cabecera `Server` no revela la versión.
  - Contenedor sin root, con sistema de archivos de solo lectura y `cap-drop ALL`.

### Por qué SAST no basta

Bandit analiza el código buscando patrones peligrosos (por ejemplo, `os.system` o `pickle`).
El XSS de Flask no corresponde a un patrón de código: se manifiesta en la **respuesta HTTP**.
Por eso Bandit informa 0 hallazgos, mientras que OWASP ZAP sí detecta *Cross Site Scripting
(Reflected)* al atacar la aplicación en ejecución. El pipeline combina ambas técnicas.

## 3. Vulnerabilidades en dependencias (SCA)

pip-audit sobre el `requirements.txt` inicial detectó **19 vulnerabilidades en 4 paquetes**:

| Paquete | Versión inicial | N.º de vulnerabilidades | Versión corregida mínima | Versión tras la actualización |
|---|---|---|---|---|
| Flask | 2.2.2 | 2 | 3.1.3 | 3.1.3 |
| Werkzeug | 2.2.2 | 10 | 3.1.9 | 3.1.9 |
| Jinja2 | 3.1.2 | 5 | 3.1.6 | 3.1.6 |
| gunicorn | 21.2.0 | 2 | 22.0.0 | 27.0.1 |

El detalle por ID (PYSEC-…) queda en `reports/sca/pip-audit.json` y en `reports/trazabilidad.md` de cada build.
