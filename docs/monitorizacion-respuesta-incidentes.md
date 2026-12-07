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

Fecha: 6-12-2026, hora de Chile (UTC-3), según el historial de alertas de Prometheus.
La simulación se generó con `scripts/simular_incidentes.sh` contra `localhost`.

| Fecha/hora | Alerta | Evidencia | Clasificación | Acción tomada |
|---|---|---|---|---|
| 22:10, 22:20 y 22:35 | IntentoXSSDetectado, IntentoSQLiDetectado, PosibleEscaneoDeVulnerabilidades | Picos de `recon_404`, `xss_attempt` y `sqli_attempt` desde 172.18.0.7 (contenedor ZAP) en los builds #1, #3 y #4 | Escaneo autorizado (DAST del pipeline) | Se verifica que el origen es el contenedor de OWASP ZAP; sin acción. Mejora: silenciar alertas durante la ventana DAST |
| 22:42 | IntentoXSSDetectado | 1 `xss_attempt` (prueba manual en el navegador) | Prueba de verificación | Se confirma que el payload se muestra como texto |
| 22:47:19 (alerta 22:47:51) | IntentoXSSDetectado | 5 eventos `xss_attempt` | Intento bloqueado (payload escapado) | Revisión de logs; sin impacto; se confirma que la salida está escapada |
| 22:47:19 (alerta 22:47:51) | IntentoSQLiDetectado | 4 eventos `sqli_attempt` | Intento sin impacto | Revisión de logs; la app no usa base de datos y el payload se muestra escapado como texto |
| 22:47:19 (alerta 22:47:51) | PosibleEscaneoDeVulnerabilidades | 30 respuestas 404 a rutas sensibles (`.env`, `.git/config`, `wp-login.php`…) | Reconocimiento | En producción: bloqueo de la IP de origen |
| 22:47:20 | (sin alerta, evento) | 1 `input_too_long` → HTTP 400 | Entrada rechazada | Ninguna adicional |
| 22:49:44 (alerta 22:51:06) | SecureDevAppCaida (prueba) | `up=0` tras `docker stop securedev-app` | Disponibilidad | 22:51:34 `docker start securedev-app`; 22:51:50 `up=1` |
