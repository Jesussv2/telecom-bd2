"""Escrituras web atómicas: precondición de versión e historial en el mismo motor."""

from app.database import BUSINESS_SCHEMA as SCHEMA
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from bson import ObjectId
from bson.decimal128 import Decimal128
import oracledb
from pymongo.errors import DuplicateKeyError
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.metadata import fields
from app.service import BusinessError, decode
from app.errors import ConcurrentChange as Conflict
from app.documents import updated_document
from app import commercial
from app.serialization import json_safe
from scripts.modelo_telecom import TABLES
from web_api import geography


class VersionRequired(BusinessError):
    pass


def serial(value):
    return json_safe(value)


def encoded(value):
    return json.dumps(
        serial(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def version(row):
    # Conserva tipos: una fecha BSON y su texto ISO deben ser versiones distintas.
    # El árbol etiquetado también evita colisiones con objetos JSON de negocio.
    def typed(value):
        if isinstance(value, dict):
            return ["object", [[str(key), typed(item)] for key, item in sorted(value.items())]]
        if isinstance(value, (list, tuple)):
            return ["array", [typed(item) for item in value]]
        if isinstance(value, datetime):
            return ["date", serial(value)]
        if isinstance(value, ObjectId):
            return ["objectId", str(value)]
        if isinstance(value, Decimal):
            return ["decimal", str(value)]
        if isinstance(value, Decimal128):
            return ["decimal128", value.bid.hex()]
        if value is None:
            return ["null"]
        if isinstance(value, bool):
            return ["boolean", value]
        if isinstance(value, int):
            return ["integer", str(value)]
        if isinstance(value, float):
            return ["float", value.hex()]
        return ["string", value]

    clean = {key: value for key, value in row.items() if key != "_version"}
    return hashlib.sha256(encoded(typed(clean)).encode("utf-8")).hexdigest()


def tagged(row):
    return dict(row, _version=version(row)) if row is not None else None


def check(before, expected):
    if not expected:
        raise VersionRequired(
            "Falta la versión del registro. Actualiza el listado y vuelve a abrirlo."
        )
    if before is None or not hmac.compare_digest(version(before), expected):
        raise Conflict(
            "Otro usuario modificó o eliminó este registro. Tus cambios no se guardaron. Consulta la versión actual antes de volver a editar."
        )


def oracle_record(cur, name, key, lock=False):
    cols = list(fields(name))
    if lock:
        cur.execute(
            f"SELECT {cols[0]} FROM {SCHEMA}.{name} WHERE {cols[0]}=:key FOR UPDATE WAIT 5",
            key=int(key),
        )
        if cur.fetchone() is None:
            return None
    cur.execute(f"SELECT {','.join(cols)} FROM {SCHEMA}.{name} WHERE {cols[0]}=:key", key=int(key))
    found = cur.fetchone()
    if found is None:
        return None
    row = dict(zip(cols, found))
    if name == "ESTACION_BASE":
        cur.execute(
            f"SELECT ubigeo FROM {SCHEMA}.ESTACION_UBIGEO WHERE id_estacion=:key", key=int(key)
        )
        match = cur.fetchone()
        code = match[0] if match else ""
        place = geography.by_code().get(code, {})
        row.update(
            ubigeo=code,
            departamento=code[:2],
            provincia=code[:4],
            departamento_nombre=place.get("departamento", "Sin clasificar"),
            provincia_nombre=place.get("provincia", "Sin clasificar"),
        )
    return row


def event(name, key, action, before, after, actor, request_id):
    return dict(
        id=str(uuid.uuid4()),
        fecha=datetime.now(timezone.utc),
        usuario=actor,
        entidad=name,
        registro=str(key),
        accion=action,
        operacion=request_id,
        antes=serial(before),
        despues=serial(after),
        version_antes=version(before) if before is not None else None,
        version_despues=version(after) if after is not None else None,
    )


def oracle_audit(cur, item):
    values = {
        **item,
        "antes": encoded(item["antes"]) if item["antes"] is not None else None,
        "despues": encoded(item["despues"]) if item["despues"] is not None else None,
    }
    cur.setinputsizes(
        fecha=oracledb.DB_TYPE_TIMESTAMP_TZ,
        antes=oracledb.DB_TYPE_CLOB,
        despues=oracledb.DB_TYPE_CLOB,
    )
    cur.execute(
        f"INSERT INTO {SCHEMA}.AUDITORIA_WEB ("
        + ",".join(values)
        + ") VALUES ("
        + ",".join(":" + key for key in values)
        + ")",
        values,
    )
    cur.setinputsizes()


def save(svc, name, values, key=None, expected=None, actor="sistema", request_id=None):
    request_id = request_id or str(uuid.uuid4())
    data = decode(name, values)
    if name == "CONTRATO" and key is None and data["estado"] == "ACTIVO":
        raise BusinessError("Utiliza «Alta de contrato y línea» para crear un contrato activo.")
    if name not in TABLES:
        return mongo_write(svc, name, data, key, expected, actor, request_id)
    with svc.oracle() as conn, conn.cursor() as cur:
        commercial.lock(cur, name, data, key)
        before = oracle_record(cur, name, key, lock=True) if key is not None else None
        if key is not None:
            check(before, expected)
        svc.validate(cur, name, data, key)
        if key is None:
            key = svc._insert(cur, name, data)
        else:
            primary = next(iter(fields(name)))
            cur.execute(
                f"UPDATE {SCHEMA}.{name} SET "
                + ",".join(k + "=:" + k for k in data)
                + f" WHERE {primary}=:record_id",
                dict(data, record_id=int(key)),
            )
        if name == "ESTACION_BASE":
            place = geography.location(values)
            cur.execute(
                f"MERGE INTO {SCHEMA}.ESTACION_UBIGEO g USING (SELECT :id_estacion AS id_estacion,:ubigeo AS ubigeo FROM dual) s ON (g.id_estacion=s.id_estacion) WHEN MATCHED THEN UPDATE SET g.ubigeo=s.ubigeo WHEN NOT MATCHED THEN INSERT (id_estacion,ubigeo) VALUES (s.id_estacion,s.ubigeo)",
                id_estacion=int(key),
                ubigeo=place["ubigeo"],
            )
        after = oracle_record(cur, name, key)
        oracle_audit(
            cur,
            event(
                name, key, "CREAR" if before is None else "EDITAR", before, after, actor, request_id
            ),
        )
        conn.commit()
        return key


def mongo_write(svc, name, data, key, expected, actor, request_id, deleting=False):
    oid = ObjectId(str(key)) if key is not None else ObjectId()
    if not deleting:
        data = dict(data, _id=oid)

    deadline = time.monotonic() + 7.0

    def transaction(session):
        if time.monotonic() > deadline:
            raise Conflict(
                "La operación superó el tiempo de coordinación entre motores. Consulta el registro antes de reintentar."
            )
        collection = svc.db[name]
        before = collection.find_one({"_id": oid}, session=session) if key is not None else None
        if key is not None:
            check(before, expected)
        if deleting:
            collection.delete_one({"_id": oid}, session=session)
        elif key is not None:
            collection.replace_one(
                {"_id": oid}, updated_document(name, before, data), session=session
            )
        else:
            try:
                collection.insert_one(data, session=session)
            except DuplicateKeyError:
                if svc.db.auditoria_web.find_one(
                    {"operacion": request_id, "registro": str(oid)},
                    {"_id": 1},
                    session=session,
                ):
                    return oid
                raise
        # Captura lo realmente almacenado (BSON redondea fechas a milisegundos).
        after = None if deleting else collection.find_one({"_id": oid}, session=session)
        item = event(
            name,
            oid,
            "ELIMINAR" if deleting else "CREAR" if key is None else "EDITAR",
            before,
            after,
            actor,
            request_id,
        )
        svc.db.auditoria_web.insert_one(dict(item, _id=item["id"]), session=session)
        return oid

    def run_transaction():
        with svc.mongo.start_session() as session:
            return session.with_transaction(
                transaction,
                read_concern=ReadConcern("snapshot"),
                write_concern=WriteConcern("majority"),
                max_commit_time_ms=7000,
            )

    if deleting:
        return run_transaction()

    with svc.oracle() as conn, conn.cursor() as cur:
        from web_api.integrity import refs

        # Todos los escritores web toman los mismos bloqueos, en orden estable.
        # Se mantienen hasta confirmar MongoDB para coordinar altas con bajas Oracle.
        for table, value in sorted({(table, value) for _, table, value in refs(name, data)}):
            primary = next(iter(fields(table)))
            cur.execute(
                f"SELECT {primary} FROM {SCHEMA}.{table} WHERE {primary}=:key FOR UPDATE WAIT 5",
                key=int(value),
            )
            if cur.fetchone() is None:
                raise BusinessError("El registro relacionado ya no existe. Revisa las referencias.")
        svc.validate(cur, name, data, key)
        return run_transaction()


def delete(svc, name, key, expected=None, actor="sistema", request_id=None):
    request_id = request_id or str(uuid.uuid4())
    if name not in TABLES:
        return mongo_write(svc, name, None, key, expected, actor, request_id, deleting=True)
    with svc.oracle() as conn, conn.cursor() as cur:
        commercial.lock(cur, name, key=key)
        before = oracle_record(cur, name, key, lock=True)
        check(before, expected)
        if name == "LINEA":
            commercial.ensure_line_can_leave(cur, key)
        primary = next(iter(fields(name)))
        from web_api.integrity import REFERENCES

        for collection, mapping in REFERENCES.items():
            target = svc.db.get_collection(collection, read_concern=ReadConcern("majority"))
            for path, table in mapping.items():
                if table == name and target.find_one({path: int(key)}, {"_id": 1}):
                    raise BusinessError(
                        "Hay registros de monitoreo asociados. Conserva el registro y cambia su estado."
                    )
        cur.execute(f"DELETE FROM {SCHEMA}.{name} WHERE {primary}=:key", key=int(key))
        oracle_audit(cur, event(name, key, "ELIMINAR", before, None, actor, request_id))
        conn.commit()


def contract(svc, contract_values, line_values, actor, request_id):
    c = decode("CONTRATO", contract_values)
    line = decode("LINEA", dict(line_values, id_contrato=1))
    with svc.oracle() as conn, conn.cursor() as cur:
        commercial.lock(cur, "CONTRATO", c)
        svc.validate(cur, "CONTRATO", c)
        cid = svc._insert(cur, "CONTRATO", c)
        line["id_contrato"] = cid
        svc.validate(cur, "LINEA", line)
        lid = svc._insert(cur, "LINEA", line)
        for name, key in [("CONTRATO", cid), ("LINEA", lid)]:
            oracle_audit(
                cur,
                event(name, key, "CREAR", None, oracle_record(cur, name, key), actor, request_id),
            )
        conn.commit()
        return cid, lid
