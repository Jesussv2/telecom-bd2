"""Catálogo INEI 2026 y ubicación auxiliar; conserva el esquema de escritorio."""

from app.database import BUSINESS_SCHEMA as SCHEMA
import json
import re
from functools import lru_cache
from pathlib import Path
from app.metadata import fields
from app.service import decode, BusinessError
from scripts.modelo_telecom import TABLES
from web_api.validation import FormValidationError

ROOT = Path(__file__).resolve().parent
GEO_MODULES = {
    "ESTACION_BASE",
    "ANTENA",
    "EQUIPO",
    "eventos_red",
    "mediciones_senal",
    "registros_conexion",
    "logs_tecnicos",
    "reportes_incidencia",
}
VIRTUAL = {
    "departamento": {
        "kind": "string",
        "required": True,
        "label": "Departamento",
        "format": "geo_department",
        "sortable": False,
    },
    "provincia": {
        "kind": "string",
        "required": True,
        "label": "Provincia",
        "format": "geo_province",
        "sortable": False,
    },
    "ubigeo": {
        "kind": "string",
        "required": True,
        "label": "UBIGEO",
        "format": "geo_district",
        "sortable": False,
    },
}


@lru_cache(maxsize=1)
def catalog():
    return json.loads((ROOT / "data/ubigeo.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def by_code():
    return {row["ubigeo"]: row for row in catalog()}


def location(values):
    errors = {}
    code = str(values.get("ubigeo", ""))
    row = by_code().get(code)
    department = str(values.get("departamento", ""))
    province = str(values.get("provincia", ""))
    if not department:
        errors["departamento"] = "Selecciona un departamento."
    if not province:
        errors["provincia"] = "Selecciona una provincia."
    if not row:
        errors["ubigeo"] = "Selecciona un distrito del catálogo."
    if row and (department != code[:2] or province != code[:4]):
        errors["ubigeo"] = "El distrito no corresponde al departamento y provincia seleccionados."
    if errors:
        raise FormValidationError(errors)
    return row


def validate_filter(geo):
    if not geo or geo == "pending":
        return geo
    if not re.fullmatch(r"(?:[0-9]{2}|[0-9]{4}|[0-9]{6})", geo) or not any(
        code.startswith(geo) for code in by_code()
    ):
        raise FormValidationError({"geo": "Selecciona una ubicación válida."})
    return geo


def station_clause(geo):
    validate_filter(geo)
    if geo == "pending":
        return (
            f"NOT EXISTS (SELECT 1 FROM {SCHEMA}.ESTACION_UBIGEO gu WHERE gu.id_estacion=gs.id_estacion)",
            {},
        )
    return (
        f"EXISTS (SELECT 1 FROM {SCHEMA}.ESTACION_UBIGEO gu WHERE gu.id_estacion=gs.id_estacion AND gu.ubigeo LIKE :geo_prefix)",
        {"geo_prefix": geo + "%"},
    )


def station_ids(svc, geo):
    if not geo:
        return None
    clause, binds = station_clause(geo)
    with svc.oracle() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT gs.id_estacion FROM {SCHEMA}.ESTACION_BASE gs WHERE " + clause, binds)
        return [row[0] for row in cur]


def decorate(svc, rows):
    if not rows:
        return rows
    found = {}
    with svc.oracle() as conn, conn.cursor() as cur:
        for offset in range(0, len(rows), 800):
            ids = {
                f"v{i}": int(row["id_estacion"])
                for i, row in enumerate(rows[offset : offset + 800])
            }
            cur.execute(
                f"SELECT id_estacion,ubigeo FROM {SCHEMA}.ESTACION_UBIGEO WHERE id_estacion IN ("
                + ",".join(":" + key for key in ids)
                + ")",
                ids,
            )
            found.update(cur.fetchall())
    for row in rows:
        code = found.get(row["id_estacion"], "")
        place = by_code().get(code, {})
        row.update(
            ubigeo=code,
            departamento=code[:2],
            provincia=code[:4],
            departamento_nombre=place.get("departamento", "Sin clasificar"),
            provincia_nombre=place.get("provincia", "Sin clasificar"),
        )
    return rows


def save_station(svc, values, key):
    place = location(values)
    raw = decode("ESTACION_BASE", dict(values, distrito=place["distrito"]))
    with svc.oracle() as conn, conn.cursor() as cur:
        svc.validate(cur, "ESTACION_BASE", raw, key)
        if key is None:
            key = svc._insert(cur, "ESTACION_BASE", raw)
        else:
            cur.execute(
                f"UPDATE {SCHEMA}.ESTACION_BASE SET "
                + ",".join(k + "=:" + k for k in raw)
                + " WHERE id_estacion=:record_key",
                dict(raw, record_key=int(key)),
            )
            if cur.rowcount != 1:
                raise BusinessError("El registro ya no existe. Actualiza el listado.")
        cur.execute(
            f"MERGE INTO {SCHEMA}.ESTACION_UBIGEO g USING (SELECT :id_estacion AS id_estacion,:ubigeo AS ubigeo FROM dual) s ON (g.id_estacion=s.id_estacion) WHEN MATCHED THEN UPDATE SET g.ubigeo=s.ubigeo WHEN NOT MATCHED THEN INSERT (id_estacion,ubigeo) VALUES (s.id_estacion,s.ubigeo)",
            id_estacion=int(key),
            ubigeo=place["ubigeo"],
        )
        conn.commit()
    return int(key)


def page(svc, name, q, status, page_size, offset, sort, desc, geo):
    if name not in GEO_MODULES:
        raise FormValidationError(
            {"geo": "Este módulo no tiene una ubicación de estación. Quita el filtro de zona."}
        )
    if name in TABLES:
        clause, binds = svc._query(name, q, status)
        zone, extra = station_clause(geo)
        binds.update(extra)
        condition = (
            f"id_estacion IN (SELECT gs.id_estacion FROM {SCHEMA}.ESTACION_BASE gs WHERE "
            + zone
            + ")"
        )
        clause += (" AND " if clause else " WHERE ") + condition
        cols = list(fields(name))
        sort = sort or cols[0]
        if sort not in cols:
            raise BusinessError("Columna no permitida.")
        order = (
            sort
            + (" DESC" if desc else " ASC")
            + ("" if sort == cols[0] else "," + cols[0] + " ASC")
        )
        with svc.oracle() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.{name}" + clause, binds)
            total = cur.fetchone()[0]
            offset = min(offset, max(0, ((total - 1) // page_size) * page_size))
            cur.execute(
                f"SELECT {','.join(cols)} FROM {SCHEMA}.{name}"
                + clause
                + f" ORDER BY {order} OFFSET {offset} ROWS FETCH NEXT {page_size} ROWS ONLY",
                binds,
            )
            rows = [dict(zip(cols, row)) for row in cur]
        if name == "ESTACION_BASE":
            rows = decorate(svc, rows)
        return rows, total, offset // page_size + 1
    ids = station_ids(svc, geo)
    condition = svc._query(name, q, status)
    if name == "eventos_red":
        match = {"id_estacion": {"$in": ids}}
    else:
        zone, binds = station_clause(geo)
        with svc.oracle() as conn, conn.cursor() as cur:
            resource_ids = {}
            for table, primary in [("ANTENA", "id_antena"), ("EQUIPO", "id_equipo")]:
                cur.execute(
                    f"SELECT {primary} FROM {SCHEMA}.{table} WHERE id_estacion IN (SELECT gs.id_estacion FROM {SCHEMA}.ESTACION_BASE gs WHERE "
                    + zone
                    + ")",
                    binds,
                )
                resource_ids[primary] = [row[0] for row in cur]
        if name == "reportes_incidencia":
            match = {
                "$or": [
                    {"recursos." + key: {"$in": values}} for key, values in resource_ids.items()
                ]
            }
        else:
            key = "id_equipo" if name == "logs_tecnicos" else "id_antena"
            match = {key: {"$in": resource_ids[key]}}
    condition = {"$and": [condition, match]}
    total = svc.db[name].count_documents(condition)
    offset = min(offset, max(0, ((total - 1) // page_size) * page_size))
    sort = sort or "_id"
    if sort not in set(fields(name)) | {"_id"}:
        raise BusinessError("Columna no permitida.")
    order = [(sort, -1 if desc or sort == "_id" else 1)] + ([] if sort == "_id" else [("_id", 1)])
    rows = list(svc.db[name].find(condition).sort(order).skip(offset).limit(page_size))
    return rows, total, offset // page_size + 1
