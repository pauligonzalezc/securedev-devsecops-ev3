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

1. **Detección**: el build #1 de Jenkins falla en la etapa SCA. pip-audit encuentra
   19 CVE en Flask 2.2.2, Werkzeug 2.2.2, Jinja2 3.1.2 y gunicorn 21.2.0.
   Dependabot genera las mismas alertas en GitHub.
2. **Propuesta**: Dependabot abre el PR agrupado `deps: bump the dependencias-python group`.
3. **Verificación previa al merge**: Jenkins ejecuta el pipeline sobre la rama del PR:
   - pip-audit: *No known vulnerabilities found*
   - pytest: 9/9 OK con las nuevas versiones (sin regresiones)
   - Bandit y ZAP: sin hallazgos nuevos
4. **Integración**: merge del PR y nuevo build verde sobre `main`, con despliegue de la nueva imagen.
5. **Registro**: commit del merge, número de build, `pip-audit.json`, SBOM y `trazabilidad.md` archivados.

Versiones resultantes (verificadas localmente con pip-audit = 0 vulnerabilidades y 9/9 tests):

```
Flask==3.1.3
Werkzeug==3.1.9
Jinja2==3.1.6
MarkupSafe==3.0.4
itsdangerous==2.2.0
click==8.1.8   (o la última que proponga Dependabot)
gunicorn==23.0.0
prometheus-client==0.26.0
```
