# Monitorización del entorno de producción y respuesta a incidentes

## 1. Arquitectura

```
 securedev-app (/metrics) ──scrape 15s──> Prometheus ──> reglas de alerta (alerts.yml)
          │                                   │
   logs de seguridad                          └──> Grafana (dashboard "SecureDev")
   (docker logs)
```

## 2. Métricas instrumentadas en la app

| Métrica | Tipo | Uso |
|---|---|---|
| `securedev_http_requests_total{method,endpoint,status}` | Counter | Tráfico y tasa de errores |
| `securedev_http_request_duration_seconds` | Histogram | Latencia p95 (disponibilidad/DoS) |
| `securedev_security_events_total{type}` | Counter | Eventos de seguridad: `xss_attempt`, `sqli_attempt`, `recon_404`, `input_too_long` |
| `up{job="securedev-app"}` | Gauge (Prometheus) | Disponibilidad |

## 3. Dashboard Grafana (provisionado como código)

`monitoring/grafana/dashboards/securedev.json`. Paneles: estado de la app,
eventos de seguridad en la última hora, alertas activas, peticiones, eventos
por tipo, peticiones por código HTTP, latencia p95 y tabla de alertas activas.
Se refresca cada 10 s.

## 4. Reglas de alerta

| Alerta | Condición | Severidad |
|---|---|---|
| SecureDevAppCaida | `up == 0` durante 1 min | Crítica |
| IntentoXSSDetectado | algún `xss_attempt` en 5 min | Advertencia |
| IntentoSQLiDetectado | algún `sqli_attempt` en 5 min | Advertencia |
| PosibleEscaneoDeVulnerabilidades | más de 20 respuestas 404 en 5 min | Advertencia |
| TasaDeErrores5xxAlta | más del 5 % de respuestas 5xx durante 2 min | Advertencia |
| LatenciaAlta | p95 > 500 ms durante 2 min | Advertencia |

## 5. Procedimiento de respuesta (runbook)

| Fase | Acción |
|---|---|
| 1. Detección | Alerta en Prometheus/Grafana (panel "Alertas activas" en rojo). |
| 2. Análisis | `docker logs securedev-app 2>&1 \| grep "evento="` → IP de origen, ruta, tipo y payload. Correlacionar con el panel "Eventos por tipo". |
| 3. Contención | Si el origen es una IP externa: bloquearla en el firewall/WAF. Si hay indicios de compromiso: `docker stop securedev-app` y redesplegar la última imagen verificada desde Jenkins. |
| 4. Erradicación | Confirmar que el payload fue neutralizado (XSS escapado, entrada rechazada). Si se detecta un vector no cubierto: crear un test que lo reproduzca, corregir y dejar que el pipeline lo valide. |
| 5. Recuperación | Redespliegue desde Jenkins y verificación de `up=1` y del panel en verde. |
| 6. Lecciones aprendidas | Registrar el incidente (tabla de abajo), ajustar umbrales y reglas ZAP. |

## 6. Registro de incidentes (simulación de laboratorio)

Generados con `scripts/simular_incidentes.sh` contra `localhost`:

| Fecha/hora | Alerta | Evidencia | Clasificación | Acción tomada |
|---|---|---|---|---|
| _completar_ | IntentoXSSDetectado | 5 eventos `xss_attempt` | Intento bloqueado (payload escapado) | Revisión de logs; sin impacto; se confirma que la salida está escapada |
| _completar_ | IntentoSQLiDetectado | 4 eventos `sqli_attempt` | Intento sin impacto | Revisión de logs; el endpoint no ejecuta SQL y el módulo SQL usa consultas parametrizadas |
| _completar_ | PosibleEscaneoDeVulnerabilidades | 30 respuestas 404 a rutas sensibles (`.env`, `.git/config`, `wp-login.php`…) | Reconocimiento | En producción: bloqueo de la IP de origen |
| _completar_ | (sin alerta, evento) | 1 `input_too_long` → HTTP 400 | Entrada rechazada | Ninguna adicional |
| _completar_ | SecureDevAppCaida (opcional) | `up=0` | Disponibilidad | `docker start securedev-app`; verificación de `up=1` |
