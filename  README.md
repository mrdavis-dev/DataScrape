# ETL Contactos Empresariales (Scraping + Filtro “Tech” + Log API)

Pipeline ETL dockerizado que:
1) **Extrae** contactos desde una web (tabla HTML).
2) **Filtra** por el criterio solicitado: **empresa que contenga “Tech”** (case-insensitive).
3) **(Opcional)** Inserta en MongoDB con la estructura requerida.
4) **Registra** cada corrida en la **API ETL** (`POST /api/etl`).
5) Implementa los **Plus**: reintentos, validación, scheduling, métricas, deduplicación y logs JSON.

> **Nota:** Por defecto corre en **DRY-RUN** (no guarda en Mongo). Sólo imprime data RAW/transformada y registra el resumen en el API (si está habilitado).

---

## 🧱 Arquitectura rápida

- **extract_data()** → `requests` + `BeautifulSoup` → lee tabla `<table>` y arma una lista de dicts RAW.
- **transform_data()** → filtra por `FILTER_CRITERIA` (default `Tech`), convierte fechas, **dedup** intra-ejecución por `(empresa, email)`, valida campos y genera la estructura objetivo.
- **load_data()** → si `MONGO_ENABLED=1`, inserta en `contactos_empresariales`. En DRY-RUN sólo cuenta/imprime.
- **post_etl_api()** → registra la corrida en `POST {API_BASE_URL}/etl`.
- **run_once()** → ejecuta todo y emite **métricas**: `extract_secs`, `matched`, `after_dedup`, `valid`, `invalid`, `load_secs`, `total_secs`.
- **Scheduling** opcional con `SCHEDULE_EVERY_MINUTES` (loop con `sleep`).

---

## ⚙️ Variables de entorno

| Variable | Default | Descripción |
|---|---|---|
| `WEB_URL` | `http://1.0.1.1:1234` *(ejemplo)* | URL de la página con la tabla HTML a scrapear. |
| `API_BASE_URL` | `http://52.0.216.22:7300/api` | Base de la API ETL. |
| `FILTER_CRITERIA` | `Tech` | Criterio de filtro (contiene, case-insensitive). |
| `API_ENABLED` | `1` | `1` para llamar al API; `0` para no llamar durante pruebas. |
| `MONGO_ENABLED` | `0` | `1` para insertar en Mongo; `0` DRY-RUN (no guarda). |
| `MONGO_URI` | `mongodb://etl_user:etl_pass123@host:27017/etl_db` | URI Mongo. Usa la DB incluida en la URI. |
| `SCHEDULE_EVERY_MINUTES` | `0` | `0` ejecuta una vez. `>0` programa cada N minutos. |
| `PROCESO_DESCRIPCION` | `"Extracción y carga de contactos empresariales - Empresas Tech"` | Texto que se envía al API ETL. |

---

## 🖥️ Ejecución local (sin Docker)

> Requiere Python 3.10+.

```bash
python -m venv venv && source venv/bin/activate
pip install --no-cache-dir requests beautifulsoup4 pymongo urllib3
export WEB_URL="http://1.0.1.1:1234"
export API_BASE_URL="http://52.0.216.22:7300/api"
export API_ENABLED=1
export MONGO_ENABLED=0   # DRY-RUN
python etl.py            # imprime RAW + transformado, registra en API
