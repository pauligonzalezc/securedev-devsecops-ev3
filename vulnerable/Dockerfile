# IMAGEN SOLO PARA LÍNEA BASE DAST (OWASP ZAP). NUNCA USAR EN PRODUCCIÓN.
# Ejecuta el código original vulnerable_xss_flask.py sin modificar, para
# comparar los hallazgos de ZAP antes y después de la corrección.
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir Flask==2.2.2 Werkzeug==2.2.2
COPY vulnerable_xss_flask.py .
EXPOSE 5000
CMD ["python", "-m", "flask", "--app", "vulnerable_xss_flask", "run", "--host", "0.0.0.0", "--port", "5000"]
