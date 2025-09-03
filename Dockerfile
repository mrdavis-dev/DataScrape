# Usar Python 3.9 slim como imagen base
FROM python:3.9-slim

# Establecer variables de entorno
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Crear directorio de trabajo
WORKDIR /app

# Copiar archivos de requisitos primero para aprovechar el cache de Docker
COPY requirements.txt .

# Instalar dependencias del sistema y Python
RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    gcc \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove gcc \
    && rm -rf /var/lib/apt/lists/*

# Copiar el código de la aplicación
COPY etl.py .

# Crear usuario no-root para seguridad
RUN adduser --disabled-password --gecos '' --shell /bin/bash appuser && chown -R appuser:appuser /app
USER appuser

# Variables de entorno con valores por defecto
ENV WEB_URL="http://52.0.216.22:7080"
ENV API_BASE_URL="http://52.0.216.22:7300/api"
ENV MONGO_URI="mongodb://etl_user:etl_pass123@52.0.216.22:27017/etl_tracker"
ENV FILTER_CRITERIA="Tech"
ENV PROCESO_DESCRIPCION="Extracción y carga de contactos empresariales - Empresas Tech"

# Comando por defecto
CMD ["python", "etl.py"]
