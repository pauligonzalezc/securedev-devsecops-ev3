# Guía de ejecución paso a paso (con pantallazos)

Cada 📸 indica un pantallazo para pegar en `Desarrollo EV3.docx`. El número
**[S-x]** coincide con el marcador en el informe.

Tiempo estimado: 1,5–2 horas (la primera vez Docker descarga varias imágenes).

---

## 0. Requisitos

1. **Docker Desktop para Mac (Apple Silicon)**: https://www.docker.com/products/docker-desktop
   Instálalo, ábrelo y espera a que diga *Engine running*. En
   *Settings → Resources* asígnale al menos **4 GB de RAM**.
2. Verifica en la Terminal:
   ```bash
   docker --version
   ```
   ```bash
   docker run --rm hello-world
   ```
3. Git ya está instalado. Cuenta de GitHub: `pauligonzalezc`.

---

## 1. Subir el repositorio a GitHub

1. En GitHub: **New repository**
   - Nombre: `securedev-devsecops-ev3`
   - Visibilidad: **Public** (recomendado: Jenkins lo clona sin credenciales).
     Si lo haces privado, tendrás que crear un *Personal Access Token* y
     agregarlo como credencial en Jenkins.
   - **No** marques "Add README" (el repo ya tiene contenido).
2. En la Terminal, dentro de la carpeta del proyecto:
   ```bash
   cd "/Users/paulinagonzalezcastro/Desktop/DUOC2025/Cyberseg 2/EV3/securedev-devsecops-ev3"
   ```
   ```bash
   git remote add origin https://github.com/pauligonzalezc/securedev-devsecops-ev3.git
   ```
   ```bash
   git push -u origin main
   ```
   (Si pide contraseña, usa un *Personal Access Token* de GitHub o inicia
   sesión con GitHub Desktop.)

📸 **[S-1]** Repositorio en GitHub mostrando las carpetas y la lista de commits (`Commits`).

---

## 2. Activar Dependabot

1. En el repo: **Settings → Advanced Security** (o *Code security*).
2. Activa: **Dependency graph**, **Dependabot alerts**, **Dependabot security updates**
   y **Grouped security updates**.
3. El archivo `.github/dependabot.yml` ya activa las *version updates*.
   Para forzar la primera ejecución: **Insights → Dependency graph → Dependabot →
   `requirements.txt` → Check for updates**.
4. En unos minutos aparecerán:
   - Pestaña **Security → Dependabot**: alertas de Flask, Werkzeug, Jinja2 y gunicorn.
   - Pestaña **Pull requests**: un PR agrupado `deps: bump the dependencias-python group...`

📸 **[S-2]** `Settings` con Dependabot activado.
📸 **[S-3]** `Security → Dependabot alerts` con la lista de vulnerabilidades.
📸 **[S-4]** El Pull Request de Dependabot (pestaña *Files changed* con las versiones antiguas y nuevas).

> **No hagas merge todavía**: primero lo verificaremos en Jenkins (paso 6).

---

## 3. Levantar el entorno (Jenkins + Prometheus + Grafana)

```bash
cp .env.example .env
```
Edita `.env` y pon una contraseña propia para Grafana (`open -e .env`). Después:
```bash
docker compose up -d --build
```
```bash
docker compose ps
```
Deben aparecer `jenkins`, `prometheus` y `grafana` en estado *running*.

📸 **[S-5]** Salida de `docker compose ps` (o Docker Desktop → Containers).

---

## 4. Configurar Jenkins

1. Abre http://localhost:8080
2. Clave inicial:
   ```bash
   docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
   ```
3. **Install suggested plugins** → crea tu usuario administrador.
4. **New Item** → nombre `securedev-pipeline` → tipo **Pipeline** → OK.
5. En *Pipeline*:
   - Definition: **Pipeline script from SCM**
   - SCM: **Git**
   - Repository URL: `https://github.com/pauligonzalezc/securedev-devsecops-ev3.git`
   - Branch Specifier: `*/main`
   - Script Path: `Jenkinsfile`
6. **Save**.

📸 **[S-6]** Configuración del job (sección Pipeline from SCM).

---

## 5. Primera ejecución: el pipeline DETECTA las dependencias vulnerables

1. **Build Now** (build #1).
2. Resultado esperado: pasan *Checkout*, *Build*, *Pruebas* y *SAST*, y el
   pipeline **se detiene en "SCA - Dependencias (pip-audit)"** porque encuentra
   **19 vulnerabilidades conocidas** en Flask 2.2.2, Werkzeug 2.2.2, Jinja2 3.1.2
   y gunicorn 21.2.0. Así funciona el *quality gate*: no se despliega
   software con CVE conocidas.

> En el **build #1** Jenkins recién registra los parámetros del job, así que esa primera
> ejecución solo advierte de las vulnerabilidades. Lanza un segundo build (**Build with Parameters**
> con `FAIL_ON_VULN_DEPS` marcado): ahí la etapa SCA sí bloquea.

📸 **[S-7]** *Stage View* del build #2 con la etapa SCA en rojo.
📸 **[S-8]** *Console Output* mostrando la tabla de pip-audit (Name / Version / ID / Fix Versions).
📸 **[S-9]** *Console Output* de la etapa SAST: Bandit informa **0 hallazgos** tanto en
`vulnerable/` como en `app/` (no detecta el XSS; por eso existe la etapa ZAP).

3. (Opcional, para ver el resto de etapas antes de actualizar) **Build with Parameters**
   → desmarca `FAIL_ON_VULN_DEPS` → Build.

---

## 6. Verificar la actualización de Dependabot ANTES de integrarla

1. En GitHub, copia el nombre de la rama del PR de Dependabot
   (ej. `dependabot/pip/dependencias-python-abc123`).
2. Jenkins → `securedev-pipeline` → **Configure** → Branch Specifier:
   `*/dependabot/pip/dependencias-python-abc123` → Save → **Build Now**.
3. Esperado: **todas las etapas en verde**. pip-audit: *No known vulnerabilities found*,
   9 tests OK, Bandit sin severidades media/alta y ZAP sin alertas bloqueantes.
   Así se comprueba que la actualización no introduce vulnerabilidades ni rompe la app.

📸 **[S-10]** Stage View del build sobre la rama de Dependabot, todo en verde.
📸 **[S-11]** Console Output de pip-audit: `No known vulnerabilities found`.

4. En GitHub: **Merge pull request** en el PR de Dependabot.
5. Jenkins → Configure → vuelve a dejar `*/main` → Save → **Build Now**
   (o espera hasta 5 minutos, porque el `pollSCM` lo lanza solo).

📸 **[S-12]** PR de Dependabot en estado *Merged* y alertas en estado *Closed* (Security → Dependabot → Closed).
📸 **[S-13]** Stage View del build sobre `main` con todas las etapas en verde.

> **Plan B** si Dependabot no crea el PR a tiempo: edita `requirements.txt` con
> las versiones de la sección 3 de `docs/gestion-dependencias.md`, haz commit y push
> y documenta que la actualización fue manual pero verificada por pip-audit.

---

## 7. Revisar los resultados de seguridad en Jenkins

En el build verde:

- **Test Result**: 9 pruebas OK.  📸 **[S-14]**
- **Artifacts** (`reports/`):
  - `bandit/bandit-vulnerable.html` y `bandit/bandit-app.html`  📸 **[S-15]**
  - `zap/zap-vulnerable.html`: ZAP detecta **Cross Site Scripting (Reflected)** (riesgo alto) en el código original.  📸 **[S-16]**
  - `zap/zap-app.html`: app corregida **sin XSS**, solo alertas informativas o bajas.  📸 **[S-17]**
  - `sca/pip-audit.json`, `sca/sbom-cyclonedx.json` (SBOM)
  - `trazabilidad.md`: resumen de la ejecución con los hashes SHA-256 de cada reporte.  📸 **[S-18]**
- **Console Output** de la etapa *DAST - OWASP ZAP* con el resumen PASS/WARN/FAIL.  📸 **[S-19]**

> Si los HTML se ven sin estilos en "Reportes de seguridad", es por la CSP de
> Jenkins: descárgalos desde *Artifacts* y ábrelos en el navegador.

Para ver la app desplegada: http://localhost:8000/?input=Hola
y prueba http://localhost:8000/?input=%3Cscript%3Ealert(1)%3C/script%3E (se muestra como texto y no se ejecuta).  📸 **[S-20]**

---

## 8. Monitorización con Grafana

1. Prometheus: http://localhost:9090/targets → `securedev-app` en **UP**.  📸 **[S-21]**
2. Grafana: http://localhost:3000 → usuario `admin` y la contraseña de tu `.env`.
   **Dashboards → SecureDev → SecureDev - Monitorización de seguridad**.  📸 **[S-22]** (estado normal)
3. Simula un incidente (tráfico de ataque **solo contra tu localhost**):
   ```bash
   ./scripts/simular_incidentes.sh
   ```
4. Espera unos 30 segundos y refresca:
   - Grafana: suben "Eventos de seguridad", el gráfico por tipo (xss_attempt,
     sqli_attempt, recon_404, input_too_long) y aparecen "Alertas activas".  📸 **[S-23]**
   - Prometheus → http://localhost:9090/alerts → `IntentoXSSDetectado`,
     `IntentoSQLiDetectado` y `PosibleEscaneoDeVulnerabilidades` en **FIRING**.  📸 **[S-24]**
5. Respuesta al incidente: revisa los logs de seguridad de la app:
   ```bash
   docker logs securedev-app 2>&1 | grep "evento="
   ```
   📸 **[S-25]** Logs con IP, ruta y payload de cada intento.
6. (Opcional) Simula una caída: `docker stop securedev-app`. Al minuto, la alerta
   `SecureDevAppCaida` pasa a FIRING y el panel "Estado de la app" muestra CAÍDA.
   Recupera con `docker start securedev-app`.  📸 **[S-26]**

Las acciones de respuesta están en `docs/monitorizacion-respuesta-incidentes.md`.

---

## 9. Evidencias de trazabilidad

```bash
git log --oneline --graph
```
```bash
docker inspect securedev-app --format '{{json .Config.Labels}}'
```
📸 **[S-27]** `git log` con el commit de la corrección (VULN-01) y el merge de Dependabot.
📸 **[S-28]** Labels de la imagen desplegada (commit y número de build de Jenkins).

---

## 10. Apagar el entorno

```bash
docker compose down
```
```bash
docker rm -f securedev-app
```
(`docker compose down -v` borra también los datos de Jenkins y Grafana.)

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `permission denied ... docker.sock` en Jenkins | Verifica que Docker Desktop esté corriendo y que el contenedor se levantó con `user: root` (docker-compose.yml). |
| Puerto 8080/3000/9090 ocupado | Cierra la aplicación que lo usa o cambia el puerto izquierdo en `docker-compose.yml`. |
| ZAP tarda mucho | Es normal: el *full scan* hace ataques activos (3–6 min por app). |
| `GRAFANA_ADMIN_PASSWORD` no definida | Crea el archivo `.env` (paso 3). |
| `securedev-app` DOWN en Prometheus | La app solo existe después de que el pipeline llega a la etapa *Deploy*. |
