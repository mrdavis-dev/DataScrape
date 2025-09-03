# DataScrape ETL

Sistema ETL (Extract, Transform, Load) para extraer información de contactos empresariales desde una página web, filtrar empresas según criterios específicos, almacenar los datos en MongoDB y registrar cada proceso ETL mediante una API REST.

## 📋 Descripción

Este proyecto implementa un proceso ETL que:
- **Extrae** datos de contactos empresariales desde una tabla HTML
- **Transforma** y filtra los datos según criterios específicos (empresas que contengan "Tech")
- **Carga** los datos procesados en MongoDB
- **Registra** cada proceso ETL mediante una API REST

## 🚀 Características

- Scraping de datos desde páginas web HTML
- Filtrado inteligente por criterios de empresa
- Validación de cargos directivos
- Eliminación de duplicados
- Validación de fechas
- Logging estructurado en JSON
- Containerización con Docker
- Variables de entorno configurables

## 📦 Estructura del Proyecto

```
DataScrape/
├── etl.py              # Script principal del ETL
├── requirements.txt    # Dependencias de Python
├── Dockerfile         # Configuración de Docker
├── .dockerignore      # Archivos excluidos del build
├── .env              # Variables de entorno (local)
├── .gitignore        # Archivos excluidos de Git
└── README.md         # Este archivo
```

## 🛠️ Requisitos

- Python 3.9+
- Docker (opcional, para containerización)
- Acceso a la página web objetivo
- Acceso a MongoDB
- Acceso a la API REST de registro

## ⚙️ Configuración

### Variables de Entorno

Crea un archivo `.env` con las siguientes variables:

```bash
# URL de la página web para extraer datos
WEB_URL=http://52.0.216.22:7080

# URL base de la API para registrar procesos ETL
API_BASE_URL=http://52.0.216.22:7300/api

# URI de conexión a MongoDB
MONGO_URI=mongodb://etl_user:etl_pass123@52.0.216.22:27017/etl_tracker

# Criterio de filtro para empresas
FILTER_CRITERIA=Tech

# Descripción del proceso ETL
PROCESO_DESCRIPCION=Extracción y carga de contactos empresariales - Empresas Tech

# Configuración adicional
HTTP_TIMEOUT=30
LOG_LEVEL=INFO
DEBUG_MODE=false
```

## 🚀 Instalación y Ejecución

### Opción 1: Ejecución Local

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/mrdavis-dev/DataScrape.git
   cd DataScrape
   ```

2. **Crear entorno virtual:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # En Linux/Mac
   # o
   venv\Scripts\activate     # En Windows
   ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   # Editar .env con tus valores
   ```

5. **Ejecutar el ETL:**
   ```bash
   python etl.py
   ```

### Opción 2: Ejecución con Docker

1. **Construir la imagen:**
   ```bash
   docker build -t datascrape-etl .
   ```

2. **Ejecutar el contenedor:**
   ```bash
   # Ejecución básica
   docker run --rm datascrape-etl
   
   # Con variables personalizadas
   docker run --rm \
     -e WEB_URL="http://tu-servidor:7080" \
     -e FILTER_CRITERIA="Custom" \
     datascrape-etl
   
   # Usando archivo .env
   docker run --rm --env-file .env datascrape-etl
   ```

3. **Ejecutar en modo debug:**
   ```bash
   docker run --rm -it datascrape-etl bash
   ```

## 📊 Estructura de Datos

### Datos de Entrada (desde la tabla HTML)
```
| Empresa | Nombre | Apellido | Puesto | Email Corporativo | Primer Contacto |
|---------|--------|----------|--------|-------------------|-----------------|
```

### Datos de Salida (estructura transformada)
```json
{
  "empresa": "TechNova Solutions",
  "contacto": {
    "nombre": "Carlos",
    "apellido": "Mendoza", 
    "puesto": "CEO",
    "email": "carlos.mendoza@technova.com"
  },
  "fechaPrimerContacto": "2024-01-15 00:00:00",
  "fechaInsercion": "2025-09-03T04:26:18.307874",
  "procesoId": "b354821e-6233-4bee-a29f-f0d11831d10c"
}
```

## 🔍 Filtros Aplicados

1. **Filtro por empresa:** Solo empresas que contengan "Tech" (case-insensitive)
2. **Filtro por cargos:** Solo cargos directivos (CEO, CTO, Director, VP, etc.)
3. **Filtro por volumen:** Solo empresas con más de 2 contactos
4. **Validación de fechas:** Fechas en formato válido
5. **Eliminación de duplicados:** Por empresa + email

## 📈 Métricas del Proceso

El sistema reporta métricas detalladas:
- Tiempo de extracción
- Registros extraídos
- Tiempo de transformación
- Registros filtrados
- Registros válidos/inválidos
- Tiempo de carga
- Registros insertados
- Tiempo total del proceso

## 🐳 Docker

### Comandos Útiles

```bash
# Construir imagen
docker build -t datascrape-etl .

# Ejecutar una vez
docker run --rm datascrape-etl

# Ejecutar en background
docker run -d --name etl-job datascrape-etl

# Ver logs
docker logs etl-job

# Parar contenedor
docker stop etl-job

# Remover contenedor
docker rm etl-job
```

## 🧪 Testing

Para probar el ETL en modo dry-run (sin guardar en MongoDB):
```bash
docker run --rm -e DRY_RUN=true datascrape-etl
```

## 📝 Logs

El sistema genera logs estructurados en formato JSON con los siguientes eventos:
- `run.start`: Inicio del proceso
- `extract.done`: Extracción completada
- `transform.done`: Transformación completada
- `load.done`: Carga completada
- `run.metrics`: Métricas finales

## 🔧 Troubleshooting

### Problemas Comunes

1. **Error de conexión a la web:**
   ```bash
   # Verificar que la URL sea accesible
   curl http://52.0.216.22:7080
   ```

2. **Error de conexión a MongoDB:**
   ```bash
   # Verificar conexión
   mongosh "mongodb://etl_user:etl_pass123@52.0.216.22:27017/etl_tracker"
   ```

3. **Error de API REST:**
   ```bash
   # Verificar que la API esté disponible
   curl http://52.0.216.22:7300/api
   ```
