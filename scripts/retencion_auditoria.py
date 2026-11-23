"""Archiva cifrado y verifica antes de purgar auditoría histórica del negocio."""

import argparse
import base64
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.serialization import json_safe
from scripts.private_crypto import encrypt, load_key, protect_folder, save_key
from scripts.respaldos import mongo, oracle

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DAYS = 180


def target_schema(value):
    tag = os.environ.get("BD2_TEST_RUN_ID")
    if tag and not re.fullmatch("[a-f0-9]{12}", tag):
        raise ValueError("Identificador de prueba inválido; no se usa el origen.")
    expected = (
        "BD2_T_" + tag.upper() + "_B"
        if tag and re.fullmatch("[a-f0-9]{12}", tag)
        else "TELECOM_OWNER"
    )
    if value != expected:
        raise ValueError("El esquema de auditoría no corresponde al contexto activo.")
    return value


def oracle_quota(conn, schema):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT tablespace_name, ROUND(bytes / 1048576, 2), "
            "CASE WHEN max_bytes = -1 THEN -1 ELSE ROUND(max_bytes / 1048576, 2) END "
            "FROM dba_ts_quotas WHERE username=:owner ORDER BY tablespace_name",
            owner=schema,
        )
        return [
            {"tablespace": row[0], "used_mb": float(row[1]), "quota_mb": float(row[2])}
            for row in cur.fetchall()
        ]


def candidates(conn, db, schema, cutoff):
    schema = target_schema(schema)
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT id,fecha,usuario,entidad,registro,accion,operacion,antes,despues,"
            f"version_antes,version_despues FROM {schema}.AUDITORIA_WEB "
            f"WHERE fecha<:cut ORDER BY fecha,id",
            cut=cutoff,
        )
        cols = [c[0].lower() for c in cur.description]
        oracle_rows = [
            json_safe(dict(zip(cols, [v.read() if hasattr(v, "read") else v for v in row])))
            for row in cur.fetchall()
        ]
    mongo_docs = [
        json_safe(doc)
        for doc in db.auditoria_web.find({"fecha": {"$lt": cutoff}}).sort([("fecha", 1), ("id", 1)])
    ]
    return {"oracle": oracle_rows, "mongodb": mongo_docs}


def archive_and_prune(conn, db, schema, days=DEFAULT_DAYS, apply=False, now=None):
    if days < 30:
        raise ValueError("La retención mínima de auditoría del negocio es de 30 días.")
    now = datetime.now(timezone.utc) if now is None else now
    cutoff = now - timedelta(days=days)
    schema = target_schema(schema)
    data = candidates(conn, db, schema, cutoff)
    report = {
        "status": "PLAN",
        "schema": schema,
        "retention_days": days,
        "cutoff_utc": cutoff.isoformat(),
        "counts": {"oracle": len(data["oracle"]), "mongodb": len(data["mongodb"])},
        "oracle_quotas": oracle_quota(conn, schema),
    }
    if not apply or not any(data.values()):
        return report
    tag = uuid.uuid4().hex[:12]
    folder = ROOT / "exportaciones/auditoria_privada" / ("auditoria_" + tag)
    folder.mkdir(parents=True, exist_ok=False)
    protect_folder(folder)
    key = AESGCM.generate_key(bit_length=256)
    save_key(folder / "clave.dpapi.xml", key)
    files = {}
    for engine, rows in data.items():
        name = f"auditoria_{engine}.json.aes"
        plain = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        entry = encrypt(folder, name, plain, key, tag)
        cipher = (folder / name).read_bytes()
        if hashlib.sha256(cipher).hexdigest() != entry["sha256"]:
            raise RuntimeError("Archivo cifrado de auditoría incompleto.")
        restored = AESGCM(load_key(folder / "clave.dpapi.xml")).decrypt(
            base64.b64decode(entry["nonce"]),
            cipher,
            (tag + ":" + name).encode("utf-8"),
        )
        if restored != plain:
            raise RuntimeError("La verificación de descifrado de auditoría no coincidió.")
        files[name] = entry
    manifest = {
        "created_utc": now.isoformat(),
        "schema": schema,
        "retention_days": days,
        "cutoff_utc": cutoff.isoformat(),
        "counts": report["counts"],
        "files": files,
    }
    (folder / "manifiesto.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if data["oracle"]:
        with conn.cursor() as cur:
            for offset in range(0, len(data["oracle"]), 900):
                batch = [row["id"] for row in data["oracle"][offset : offset + 900]]
                binds = {f"v{i}": value for i, value in enumerate(batch)}
                cur.execute(
                    f"DELETE FROM {schema}.AUDITORIA_WEB WHERE id IN ("
                    + ",".join(":" + k for k in binds)
                    + ")",
                    binds,
                )
        conn.commit()
    if data["mongodb"]:
        mongo_ids = [doc["_id"] for doc in data["mongodb"]]
        db.auditoria_web.delete_many({"_id": {"$in": mongo_ids}})
    report["status"] = "ARCHIVADO_Y_PURGADO"
    report["folder"] = str(folder)
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Informa o archiva cifrado la auditoría histórica del negocio."
    )
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--schema", default="TELECOM_OWNER")
    args = parser.parse_args()
    with oracle(admin=True) as conn, mongo(admin=True) as client:
        db = client[os.environ["MONGO_DB"]]
        print(
            json.dumps(
                archive_and_prune(conn, db, args.schema, days=args.days, apply=args.apply),
                indent=2,
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
