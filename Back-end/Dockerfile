# ==============================================================================
# DOCKERFILE — BACK-END CONSTRUCTORA H.R. (FLASK API)
# ==============================================================================
FROM python:3.12-slim AS runtime

# Variables de entorno de Python y red
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000

WORKDIR /app

# Instalación de utilidades esenciales para compilación
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia de dependencias e instalación limpia (optimización de capas de caché)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Creación y configuración de usuario no privilegiado (Seguridad OWASP / Docker Hardening)
RUN groupadd -r appgroup && useradd -r -g appgroup -u 1001 appuser && \
    mkdir -p /app && chown -R appuser:appgroup /app

# Copia del código fuente con permisos de usuario no-root
COPY --chown=appuser:appgroup . .

USER appuser

# Puerto por defecto de exposición
EXPOSE 5000

# Comprobación de estado nativa con urllib de Python (sin dependencias externas como curl)
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request, os; port = os.getenv('PORT', '5000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health')" || exit 1

# Arranque en producción con Gunicorn enlazado al puerto dinámico $PORT (compatible con Railway)
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 120 run:app"]
