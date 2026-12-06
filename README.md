# SecureDev – Pipeline DevSecOps (EV3 OCY1102)

Pipeline CI/CD con **Jenkins + Docker** que integra revisiones de seguridad
continuas sobre el código vulnerable proporcionado en la evaluación.

> Proyecto académico — Ciberseguridad en Desarrollo (OCY1102), DUOC UC.
> Autora: Paulina González C. · Sección 020V · Docente: Leonardo Soto C.

## Arquitectura

```
GitHub (código + Dependabot)
   │  pollSCM cada 5 min
   ▼
Jenkins ─┬─ Build (docker build)
         ├─ Pruebas unitarias de seguridad (pytest)
         ├─ SAST (Bandit)
         ├─ SCA (pip-audit + SBOM CycloneDX)
         ├─ Deploy ──────────────> securedev-app :8000 ──/metrics──> Prometheus ──> Grafana
         ├─ DAST (OWASP ZAP: app original vs. corregida)
         ├─ Monitorización (verifica Prometheus/Grafana)
         └─ Trazabilidad (registro + SHA-256 + artefactos)
```

## Estructura

| Ruta | Contenido |
|---|---|
| `vulnerable/` | `vulnerable_xss_flask.py` original **sin modificar** (línea base de auditoría) |
| `app/` | Código corregido (VULN-01: XSS reflejado) |
| `tests/` | 9 pruebas unitarias de seguridad |
| `Jenkinsfile` | Pipeline declarativo |
| `Dockerfile`, `gunicorn.conf.py` | Imagen de producción endurecida |
| `docker-compose.yml`, `jenkins/` | Entorno Jenkins + Prometheus + Grafana |
| `zap/zap-rules.tsv` | Reglas del quality gate de ZAP |
| `monitoring/` | Prometheus (scrape + alertas) y Grafana (datasource + dashboard) |
| `.github/dependabot.yml` | Gestión automática de dependencias |
| `scripts/` | Registro de trazabilidad y simulador de incidentes |
| `docs/` | Registro de vulnerabilidades, dependencias, monitorización y trazabilidad |

## Inicio rápido

Ver **[GUIA_EJECUCION.md](GUIA_EJECUCION.md)**.

```bash
cp .env.example .env
docker compose up -d --build
# Jenkins http://localhost:8080 · Grafana http://localhost:3000 · Prometheus http://localhost:9090
```
