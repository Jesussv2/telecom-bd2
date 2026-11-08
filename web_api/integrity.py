"""Reconciliación de referencias lógicas; informes persistentes, sin borrado automático."""

from app.database import BUSINESS_SCHEMA as SCHEMA
import copy
import time
import uuid
from datetime import datetime, timezone
from app.metadata import fields
from app.service import BusinessError
from web_api import changes

REFERENCES = {
    "consumos_servicio": {"id_linea": "LINEA"},
    "mediciones_senal": {"id_antena": "ANTENA"},
    "registros_conexion": {"id_linea": "LINEA", "id_antena": "ANTENA"},
    "eventos_red": {"id_estacion": "ESTACION_BASE", "id_antena": "ANTENA", "id_equipo": "EQUIPO"},
    "logs_tecnicos": {"id_equipo": "EQUIPO"},
    "reportes_incidencia": {
        "id_solicitud": "SOLICITUD_ATENCION",
        "recursos.id_antena": "ANTENA",
        "recursos.id_equipo": "EQUIPO",
    },
}


def refs(name, doc):
    for path, table in REFERENCES.get(name, {}).items():
        node = doc
        for part in path.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            continue
        for index, value in enumerate(node if isinstance(node, list) else [node]):
            yield path + (f".{index}" if isinstance(node, list) else ""), table, value


def run(svc, store, actor="programador", cancel=None):
    holder = str(uuid.uuid4())
    if not store.lease("integrity", holder, 600):
        raise BusinessError("Ya existe una revisión de consistencia en curso.")
    started = time.time()
    result = {
        "id": holder,
        "started": datetime.now(timezone.utc).isoformat(),
        "actor": actor,
        "status": "CLEAN",
        "documents": 0,
        "references": 0,
        "issue_count": 0,
        "findings": [],
        "limit": 50,
    }
    try:
        ids = {}
        stations = {}
        with svc.oracle() as conn, conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            for table in ["LINEA", "ANTENA", "EQUIPO", "ESTACION_BASE", "SOLICITUD_ATENCION"]:
                pk = next(iter(fields(table)))
                cur.execute(
                    f"SELECT {pk}"
                    + (",id_estacion" if table in ("ANTENA", "EQUIPO") else "")
                    + f" FROM {SCHEMA}.{table}"
                )
                rows = cur.fetchall()
                ids[table] = {r[0] for r in rows}
                if cancel and cancel.is_set():
                    raise InterruptedError()
                if table in ("ANTENA", "EQUIPO"):
                    stations[table] = dict(rows)
        for name in REFERENCES:
            for doc in svc.db[name].find({}).batch_size(500):
                if cancel and cancel.is_set():
                    raise InterruptedError()
                if time.time() - started > 120:
                    raise TimeoutError("Revisión acotada a dos minutos")
                result["documents"] += 1
                for path, table, value in refs(name, doc):
                    result["references"] += 1
                    kind = None
                    if (
                        not isinstance(value, int)
                        or isinstance(value, bool)
                        or value not in ids[table]
                    ):
                        kind = "REFERENCIA_INEXISTENTE"
                    elif (
                        name == "eventos_red"
                        and table in stations
                        and doc.get("id_estacion")
                        and stations[table].get(value) != doc["id_estacion"]
                    ):
                        kind = "ESTACION_DISTINTA"
                    if kind:
                        result["issue_count"] += 1
                        if len(result["findings"]) < result["limit"]:
                            result["findings"].append(
                                {
                                    "collection": name,
                                    "key": str(doc["_id"]),
                                    "path": path,
                                    "target_table": table,
                                    "value": value,
                                    "kind": kind,
                                    "version": changes.version(doc),
                                }
                            )
        result["status"] = "ISSUES" if result["issue_count"] else "CLEAN"
    except InterruptedError:
        result["status"] = "CANCELLED"
    except Exception:
        result["status"] = "ERROR"
        result["error"] = (
            "No se pudo completar la lectura de ambos motores. Reintenta con las bases disponibles."
        )
    finally:
        result["duration_ms"] = round((time.time() - started) * 1000, 2)
        try:
            store.save_run(result)
        finally:
            store.release("integrity", holder)
    return result


def repair(svc, name, key, replacements, expected, actor, reason):
    svc.write_allowed()
    if name not in REFERENCES or not replacements:
        raise BusinessError("Selecciona referencias válidas para corregir.")
    if not 10 <= len(reason.strip()) <= 300:
        raise BusinessError("Explica el motivo de la corrección con entre 10 y 300 caracteres.")
    before = svc.get(name, key)
    changes.check(before, expected)
    after = copy.deepcopy(before)
    allowed = {path: table for path, table, _ in refs(name, before)}
    if set(replacements) - set(allowed):
        raise BusinessError("Solo se permite reasignar referencias existentes.")
    for path, value in replacements.items():
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise BusinessError("El destino debe ser un identificador entero positivo.")
        node = after
        parts = path.split(".")
        for part in parts[:-1]:
            node = node[int(part)] if isinstance(node, list) else node[part]
        if isinstance(node, list):
            node[int(parts[-1])] = value
        else:
            node[parts[-1]] = value
    # La reparación cambia solo referencias: no reconstruye ni normaliza el formulario.
    # Conserva incluso grupos opcionales que contienen únicamente propiedades adicionales.
    after.pop("_version", None)
    # El historial del motor conserva actor, valores y un identificador rastreable.
    operation = str(uuid.uuid4())
    changes.mongo_write(svc, name, after, key, expected, actor, operation)
    return {"operation": operation, "collection": name, "key": key, "reason": reason.strip()}
