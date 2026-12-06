"""Configuración de gunicorn para producción."""
import gunicorn

# Oculta la versión del servidor en la cabecera "Server" (ZAP 10036).
gunicorn.SERVER = "SecureDev"

bind = "0.0.0.0:8000"
workers = 1          # 1 proceso: las métricas Prometheus quedan en un solo registro
threads = 4
timeout = 30
worker_tmp_dir = "/tmp"
accesslog = "-"
errorlog = "-"
loglevel = "info"
limit_request_line = 4094
limit_request_fields = 50
