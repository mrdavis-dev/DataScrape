import os
import re
import uuid
import json
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from time import perf_counter

# =========================
# Configuración (ENV + defaults)
# =========================
WEB_URL = os.getenv("WEB_URL", "http://52.0.216.22:7080")
API_BASE_URL = os.getenv("API_BASE_URL", "http://52.0.216.22:7300/api")  # Debe incluir /api
PROCESO_DESCRIPCION = os.getenv(
    "PROCESO_DESCRIPCION",
    "Extracción y carga de contactos empresariales - Empresas Tech"
)
FILTER_CRITERIA = os.getenv("FILTER_CRITERIA", "Tech")  # filtro único solicitado

# Flags
MONGO_ENABLED = os.getenv("MONGO_ENABLED", "1") == "1"   # DRY-RUN por defecto
API_ENABLED   = os.getenv("API_ENABLED", "1") == "1"     # API ON por defecto
SCHEDULE_EVERY_MINUTES = int(os.getenv("SCHEDULE_EVERY_MINUTES", "0"))  # 0 => run once

# Mongo
MONGO_URI = os.getenv("MONGO_URI", "mongodb://etl_user:etl_pass123@52.0.216.22:27017/etl_tracker")

# Email regex simple (RFC-like simplificado)
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,63}$")

# =========================
# HTTP Session con reintentos
# =========================
_session = None
def http():
    global _session
    if _session:
        return _session
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    retry = Retry(
        total=3,
        backoff_factor=0.5,                 # 0.5s, 1s, 2s...
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
        raise_on_status=False,
    )
    s = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    _session = s
    return _session

# =========================
# Logging JSON estructurado
# =========================
def jlog(level: str, event: str, **fields):
    rec = {
        "ts": datetime.utcnow().isoformat(),
        "level": level.upper(),
        "event": event,
        **fields,
    }
    print(json.dumps(rec, ensure_ascii=False, default=str))

# =========================
# ETL Steps
# =========================
def extract_data():
    t0 = perf_counter()
    resp = http().get(WEB_URL, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table")
    if not table:
        jlog("warning", "extract.no_table_found", url=WEB_URL)
        return [], {"extract_secs": round(perf_counter() - t0, 4), "extracted": 0}

    data = []
    for row in table.find_all("tr")[1:]:  # saltar header
        cols = [c.get_text(strip=True) for c in row.find_all("td")]
        if len(cols) < 6:
            continue
        item = {
            "empresa": cols[0],
            "nombre": cols[1],
            "apellido": cols[2],
            "puesto": cols[3],
            "email_corporativo": cols[4],
            "primer_contacto": cols[5],  # esperado YYYY-MM-DD
        }
        data.append(item)

    jlog("info", "extract.done", raw_count=len(data))
    # Imprime TODO el RAW
    print("\n===== Datos extraídos (RAW) =====")
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))

    return data, {"extract_secs": round(perf_counter() - t0, 4), "extracted": len(data)}

def validate_record(doc):
    """
    Valida campos mínimos:
    - empresa: no vacío
    - email: formato válido (si viene)
    - fechaPrimerContacto: datetime o None (parseado antes)
    Retorna (ok, reason)
    """
    if not doc.get("empresa"):
        return False, "empresa_vacia"
    email = (((doc.get("contacto") or {}).get("email")) or "").strip()
    if email and not EMAIL_RE.match(email):
        return False, "email_invalido"
    # fechaPrimerContacto puede ser None; si viene, debe ser datetime
    fpc = doc.get("fechaPrimerContacto", None)
    if fpc is not None and not isinstance(fpc, datetime):
        return False, "fechaPrimerContacto_no_datetime"
    return True, "ok"

def transform_data(raw):
    t0 = perf_counter()
    # Filtro: empresa contiene 'Tech' (case-insensitive)
    matches = [r for r in raw if re.search(FILTER_CRITERIA, r.get("empresa", ""), re.I)]

    # Mapear a estructura objetivo
    out = []
    invalid_fecha_parse = 0
    for r in matches:
        # parse fecha
        fpc = (r.get("primer_contacto") or "").strip()
        fecha_dt = None
        if fpc:
            try:
                fecha_dt = datetime.strptime(fpc, "%Y-%m-%d")
            except ValueError:
                try:
                    fecha_dt = datetime.fromisoformat(fpc)
                except Exception:
                    invalid_fecha_parse += 1
                    fecha_dt = None

        out.append({
            "empresa": r["empresa"],
            "contacto": {
                "nombre": r.get("nombre", ""),
                "apellido": r.get("apellido", ""),
                "puesto": r.get("puesto", ""),
                "email": r.get("email_corporativo", ""),
            },
            "fechaPrimerContacto": fecha_dt,      # datetime o None
            "fechaInsercion": datetime.utcnow(),  # datetime UTC actual
            "procesoId": str(uuid.uuid4()),
        })

    # Deduplicación por (empresa, email) dentro de la corrida
    dedup_key = lambda d: (d["empresa"].strip().lower(), (d["contacto"]["email"] or "").strip().lower())
    seen = set()
    dedup_out = []
    for d in out:
        k = dedup_key(d)
        if k in seen:
            continue
        seen.add(k)
        dedup_out.append(d)

    # Validación de datos antes de “insertar”
    valid_out = []
    invalid_items = []
    for d in dedup_out:
        ok, reason = validate_record(d)
        if ok:
            valid_out.append(d)
        else:
            invalid_items.append({"reason": reason, "doc": d})

    # Imprime TODO el transformado válido (sin límite)
    print("\n===== Datos transformados (FILTRADOS: empresa contiene 'Tech') =====")
    print(json.dumps(valid_out, ensure_ascii=False, indent=2, default=str))

    # Métricas de transform
    metrics = {
        "transform_secs": round(perf_counter() - t0, 4),
        "matched": len(matches),
        "after_dedup": len(dedup_out),
        "valid": len(valid_out),
        "invalid": len(invalid_items),
        "invalid_fecha_parse": invalid_fecha_parse,
    }

    if invalid_items:
        jlog("warning", "transform.invalid_items", invalid=len(invalid_items))

    return valid_out, metrics

def load_data(docs):
    """
    DRY-RUN por defecto: NO guarda en Mongo, solo retorna el conteo.
    Si MONGO_ENABLED == True, inserta en 'contactos_empresariales'.
    """
    t0 = perf_counter()
    if not docs:
        return 0, {"load_secs": round(perf_counter() - t0, 4), "inserted": 0, "mode": "dry"}

    if not MONGO_ENABLED:
        jlog("info", "load.dry_run", count=len(docs))
        return len(docs), {"load_secs": round(perf_counter() - t0, 4), "inserted": len(docs), "mode": "dry"}

    # Guardado real en Mongo
    inserted = 0
    try:
        from pymongo import MongoClient  # lazy import
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client.get_default_database()
        col = db["contactos_empresariales"]
        res = col.insert_many(docs, ordered=False)
        inserted = len(res.inserted_ids)
        mode = "mongo"
    except Exception as e:
        jlog("error", "load.mongo_error", error=str(e))
        mode = "mongo_error"
    finally:
        return inserted, {"load_secs": round(perf_counter() - t0, 4), "inserted": inserted, "mode": mode}

def post_etl_api(cantidad, descripcion):
    if not API_ENABLED:
        jlog("info", "api.disabled", cantidadDatos=cantidad, descripcion=descripcion)
        return None, None
    url = f"{API_BASE_URL.rstrip('/')}/etl"
    payload = {
        "cantidadDatos": int(cantidad) if cantidad is not None else 0,
        "descripcion": str(descripcion),
        # "fechaEjecucion": datetime.utcnow().isoformat()  # opcional
    }
    r = http().post(url, json=payload, timeout=15)
    if r.status_code not in (200, 201):
        raise requests.HTTPError(f"POST {url} => {r.status_code}: {r.text}")
    try:
        data = r.json().get("data", {})
        etl_id = data.get("id")
    except Exception:
        data, etl_id = None, None
    return data, etl_id

def run_once():
    run_start = perf_counter()
    jlog("info", "run.start", dry=not MONGO_ENABLED)

    # Log de inicio (cantidad 0)
    try:
        post_etl_api(0, f"START{' [DRY RUN]' if not MONGO_ENABLED else ''}: {PROCESO_DESCRIPCION}")
    except Exception as e:
        jlog("warning", "api.start_log_failed", error=str(e))

    # Extract
    raw, mx_extract = extract_data()

    # Transform + validate + dedup
    docs, mx_transform = transform_data(raw)

    # Load (o DRY)
    inserted, mx_load = load_data(docs)

    # Métricas totales
    total_secs = round(perf_counter() - run_start, 4)
    metrics = {**mx_extract, **mx_transform, **mx_load, "total_secs": total_secs}
    jlog("info", "run.metrics", **metrics)

    # Log de éxito
    try:
        post_etl_api(inserted, f"{PROCESO_DESCRIPCION}{' [DRY RUN]' if not MONGO_ENABLED else ''}")
    except Exception as e:
        jlog("warning", "api.success_log_failed", error=str(e))

    # Resumen humano
    print("\n===== RESUMEN =====")
    print(json.dumps({
        "inserted_or_processed": inserted,
        **metrics
    }, ensure_ascii=False, indent=2, default=str))

def main():
    if SCHEDULE_EVERY_MINUTES > 0:
        jlog("info", "scheduler.started", every_minutes=SCHEDULE_EVERY_MINUTES)
        while True:
            try:
                run_once()
            except Exception as e:
                jlog("error", "run.failed", error=str(e))
                # Log de fallo en API (best effort)
                try:
                    post_etl_api(0, f"FAILED: {PROCESO_DESCRIPCION} - {e}")
                except Exception:
                    pass
            # espera exacta en minutos
            time.sleep(SCHEDULE_EVERY_MINUTES * 60)
    else:
        try:
            run_once()
        except Exception as e:
            jlog("error", "run.failed", error=str(e))
            try:
                post_etl_api(0, f"FAILED: {PROCESO_DESCRIPCION} - {e}")
            except Exception:
                pass
            raise

if __name__ == "__main__":
    main()
