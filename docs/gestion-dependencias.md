# Gestión de dependencias y política de parcheo

## 1. Herramientas

| Herramienta | Función | Dónde |
|---|---|---|
| **Dependabot** | Vigila diariamente PyPI y Docker Hub, crea alertas de CVE y Pull Requests de actualización | `.github/dependabot.yml` |
| **pip-audit** | Audita `requirements.txt` contra la base de datos PyPA/OSV en cada build y bloquea el pipeline si hay CVE | Etapa *SCA* del `Jenkinsfile` |
| **SBOM CycloneDX** | Inventario de componentes de cada build (para auditorías) | `reports/sca/sbom-cyclonedx.json` |
| **Versiones fijadas** (`==`) | Builds reproducibles: la misma versión en desarrollo, CI y producción | `requirements*.txt` |

Ecosistemas vigilados por Dependabot: `pip` (diario), `docker` para el
Dockerfile de la app y el de Jenkins (semanal), y `docker-compose` para las
imágenes de Prometheus y Grafana (semanal). Las dependencias Python se agrupan en
**un solo PR**, porque Flask, Werkzeug y Jinja2 son interdependientes y deben
probarse juntas.

## 2. Política de gestión de riesgos y parcheo

| Severidad CVE (CVSS) | Plazo máximo para parchear | Acción del pipeline |
|---|---|---|
| Crítica (9.0–10) | 48 horas | Bloquea el despliegue |
| Alta (7.0–8.9) | 7 días | Bloquea el despliegue |
| Media (4.0–6.9) | 30 días | Bloquea el despliegue (excepción documentada con `FAIL_ON_VULN_DEPS=false`) |
| Baja (<4.0) | Próximo ciclo de mantenimiento | Bloquea el despliegue (excepción documentada) |

Reglas:
1. Ninguna actualización se integra sin pasar el pipeline completo (tests, SAST, SCA y DAST).
2. Las actualizaciones *major* (ej. Flask 2 → 3) requieren que pasen todas las pruebas de seguridad.
3. Cualquier excepción (`FAIL_ON_VULN_DEPS=false`) debe quedar justificada en el PR y tener fecha de cierre.
4. Dependencias sin mantenimiento se reemplazan.

## 3. Proceso aplicado en este proyecto

1. **Detección**: el build #2 de Jenkins falla en la etapa SCA. pip-audit encuentra
   19 CVE en Flask 2.2.2, Werkzeug 2.2.2, Jinja2 3.1.2 y gunicorn 21.2.0.
   Dependabot genera las alertas equivalentes en GitHub (20 alertas).
   (En el build #1 Jenkins recién registró el parámetro `FAIL_ON_VULN_DEPS`, por lo que
   esa primera ejecución solo advirtió; desde el build #2 el bloqueo funciona como está diseñado.)
2. **Propuesta**: Dependabot abre el PR agrupado #10 *Bump the dependencias-python group with 11 updates*
   (rama `dependabot/pip/dependencias-python-c37f9aeb7d`). Los PR individuales #5–#9 se cierran sin
   merge: actualizar Flask por separado rompe la resolución (Flask 3.1.3 exige itsdangerous ≥ 2.2).
3. **Verificación previa al merge**: build #3 de Jenkins sobre la rama del PR (commit `0a570db`):
   - pip-audit: *No known vulnerabilities found*
   - pytest: 9/9 OK con las nuevas versiones (sin regresiones)
   - Bandit: 0 hallazgos; ZAP sobre la app corregida: FAIL 0 · WARN 0 · PASS 143
4. **Integración**: merge del PR (commit `d247a97`); Dependabot cierra las 20 alertas como *Fixed*.
   El build #4 sobre `main` queda en verde y despliega `securedev-app:4-d247a97`.
5. **Registro**: commit del merge, número de build, `pip-audit.json`, SBOM y `trazabilidad.md` archivados.

Versiones resultantes (PR #10; verificadas en Jenkins con pip-audit = 0 vulnerabilidades y 9/9 tests):

```
Flask==3.1.3
Werkzeug==3.1.9
Jinja2==3.1.6
MarkupSafe==3.0.4
itsdangerous==2.2.0
click==8.5.1
gunicorn==27.0.1
prometheus-client==0.26.0

# requirements-dev.txt
pytest==9.2.0
bandit==1.9.4
pip-audit==2.10.1
```
