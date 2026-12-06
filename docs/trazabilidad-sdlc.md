# Documentación y trazabilidad en el SDLC

## 1. Matriz de trazabilidad (requisito → implementación → evidencia)

| Requisito de la auditoría | Fase SDLC | Implementación | Etapa del pipeline | Evidencia auditable |
|---|---|---|---|---|
| Pipeline CI/CD con construcción, pruebas y despliegue | Integración / Entrega | `Jenkinsfile`, `Dockerfile`, `docker-compose.yml` | Build, Pruebas, Deploy | Stage View, Console Output, `image-id.txt` |
| Revisiones de seguridad continuas | Todo el ciclo | Bandit, pip-audit, ZAP y tests en cada commit (`pollSCM`) | SAST, SCA, DAST | `reports/bandit`, `reports/sca`, `reports/zap` |
| Corrección del código vulnerable | Desarrollo | `app/*.py` (VULN-01..04) | Pruebas unitarias | Commits `fix(VULN-0x)`, `junit.xml` |
| Pruebas automatizadas con OWASP ZAP | Pre-producción | `zap-full-scan.py` + `zap/zap-rules.tsv` | DAST - OWASP ZAP | `zap-vulnerable.html` y `zap-app.html` |
| Gestión de dependencias con Dependabot | Mantenimiento | `.github/dependabot.yml` + pip-audit | SCA | PR de Dependabot, `pip-audit.json`, SBOM |
| Monitorización del entorno de producción | Operación | Prometheus, `alerts.yml`, dashboard Grafana | Monitorización | `prometheus-up.json`, capturas del dashboard |
| Documentación y trazabilidad | Todo el ciclo | `docs/`, `scripts/trazabilidad.py` | `post { always }` | `trazabilidad.json/.md/.html` con SHA-256 |

## 2. Mecanismos de trazabilidad

1. **Control de versiones (Git/GitHub)**: un commit por corrección, con el ID
   de la vulnerabilidad en el mensaje (`fix(VULN-01): ...`). Los PR de
   Dependabot quedan enlazados a sus alertas.
2. **Commit → build → imagen**: la imagen se etiqueta `securedev-app:<build>-<commit>`
   y lleva las labels `org.opencontainers.image.revision` y `securedev.jenkins.build`.
   El contenedor desplegado lleva la label `securedev.commit`.
3. **Registro por ejecución**: `scripts/trazabilidad.py` genera en cada build un
   registro con job, build, commit, rama, imagen, resultados de cada herramienta
   y el **hash SHA-256 de cada reporte** (integridad para auditoría).
4. **Artefactos archivados con fingerprint** en Jenkins (`archiveArtifacts fingerprint: true`).
5. **Infraestructura como código**: la configuración de Jenkins, Prometheus,
   Grafana, ZAP y Dependabot está versionada en el repositorio.

## 3. Historial de cambios (commits)

| Commit | Descripción |
|---|---|
| `chore` | Importación del código vulnerable original (línea base de auditoría) |
| `fix(VULN-01)` | Mitigación de XSS reflejado |
| `fix(VULN-02)` | Consultas parametrizadas contra SQL Injection |
| `fix(VULN-03)` | Lista blanca y subprocess sin shell contra Command Injection |
| `fix(VULN-04)` | Reemplazo de pickle por JSON validado |
| `ci` | Pipeline Jenkins con Bandit, pip-audit, OWASP ZAP y despliegue Docker |
| `feat(monitoring)` | Prometheus, alertas y dashboard Grafana |
| `chore(deps)` | Configuración de Dependabot |
| `docs` | Documentación |
| `deps` (Dependabot) | Actualización de dependencias vulnerables (merge del PR) |

Obtener el historial real: `git log --oneline`.
