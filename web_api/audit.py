"""Consulta autenticada, paginada y de solo lectura del historial web."""

from app.database import BUSINESS_SCHEMA as SCHEMA
import json
from datetime import timezone
from app.service import BusinessError
from scripts.modelo_telecom import TABLES, COLLECTIONS

COLS = [
    "id",
    "fecha",
    "usuario",
    "entidad",
    "registro",
    "accion",
    "operacion",
    "version_antes",
    "version_despues",
]


def filters(entity="", record="", action="", user=""):
    if entity and entity not in TABLES and entity not in COLLECTIONS:
        raise BusinessError("Selecciona un módulo válido.")
    if action and action not in ("CREAR", "EDITAR", "ELIMINAR"):
        raise BusinessError("Selecciona una acción válida.")
    return {
        key: value
        for key, value in [
            ("entidad", entity),
            ("registro", record),
            ("accion", action),
            ("usuario", user),
        ]
        if value
    }


def page(svc, entity="", record="", action="", user="", page=1, size=25):
    match = filters(entity, record, action, user)
    where = " WHERE " + " AND ".join(k + "=:" + k for k in match) if match else ""
    with svc.oracle() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.AUDITORIA_WEB" + where, match)
        total = cur.fetchone()[0] + svc.db.auditoria_web.count_documents(match)
        page = min(page, max(1, (total + size - 1) // size))
        limit = page * size
        cur.execute(
            "SELECT "
            + ",".join(COLS)
            + f" FROM {SCHEMA}.AUDITORIA_WEB"
            + where
            + " ORDER BY fecha DESC,id DESC FETCH FIRST :fetch_limit ROWS ONLY",
            {**match, "fetch_limit": limit},
        )
        rows = [dict(zip(COLS, row), motor="Oracle") for row in cur]
    rows += [
        dict((k, row.get(k)) for k in COLS) | {"motor": "MongoDB"}
        for row in svc.db.auditoria_web.find(match, {"antes": 0, "despues": 0})
        .sort([("fecha", -1), ("id", -1)])
        .limit(limit)
    ]
    for row in rows:
        if row["fecha"].tzinfo is None:
            row["fecha"] = row["fecha"].replace(tzinfo=timezone.utc)
    rows.sort(key=lambda row: (row["fecha"], row["id"]), reverse=True)
    return {
        "rows": rows[(page - 1) * size : page * size],
        "total": total,
        "page": page,
        "page_size": size,
    }


def detail(svc, engine, key):
    if engine == "MongoDB":
        row = svc.db.auditoria_web.find_one({"_id": key})
        if row:
            row.pop("_id", None)
        return dict(row, motor=engine) if row else None
    if engine != "Oracle":
        raise BusinessError("Motor de auditoría inválido.")
    cols = COLS + ["antes", "despues"]
    with svc.oracle() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT " + ",".join(cols) + f" FROM {SCHEMA}.AUDITORIA_WEB WHERE id=:key", key=key
        )
        found = cur.fetchone()
        if not found:
            return None
        row = dict(zip(cols, found), motor=engine)
        for name in ("antes", "despues"):
            value = row[name]
            if hasattr(value, "read"):
                value = value.read()
            row[name] = json.loads(value) if isinstance(value, str) else value
        return row
