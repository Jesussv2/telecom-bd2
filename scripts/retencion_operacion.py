"""Archiva y verifica antes de purgar eventos de seguridad e informes antiguos."""

import argparse
import base64
import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from scripts.private_crypto import protect_folder, save_key, load_key, encrypt
from scripts.respaldos import oracle

ROOT = Path(__file__).resolve().parents[1]
POLICY = {"AUTH_EVENTS": 90, "AUTH_RUNS": 30}


def target_schema(value):
    tag = os.environ.get("BD2_TEST_RUN_ID")
    if tag and not re.fullmatch("[a-f0-9]{12}", tag):
        raise ValueError("Identificador de prueba inválido; no se usa el origen.")
    expected = (
        "BD2_T_" + tag.upper() + "_I"
        if tag and re.fullmatch("[a-f0-9]{12}", tag)
        else "TELECOM_AUTH_OWNER"
    )
    if value != expected:
        raise ValueError("El destino no pertenece a esta operación.")
    return value


def candidates(conn, schema, now):
    schema = target_schema(schema)
    result = {}
    with conn.cursor() as cur:
        for table, days in POLICY.items():
            cur.execute(
                f"SELECT * FROM {schema}.{table} WHERE occurred<:cut ORDER BY occurred,id",
                cut=now - days * 86400,
            )
            columns = [column[0].lower() for column in cur.description]
            result[table] = [
                dict(zip(columns, [v.read() if hasattr(v, "read") else v for v in row]))
                for row in cur.fetchall()
            ]
    return result


def archive_and_prune(conn, schema, apply=False, now=None):
    now = time.time() if now is None else now
    schema = target_schema(schema)
    data = candidates(conn, schema, now)
    report = {
        "status": "PLAN",
        "schema": schema,
        "policy_days": POLICY,
        "counts": {key: len(rows) for key, rows in data.items()},
        "business_audit_touched": False,
    }
    if not apply or not any(data.values()):
        return report
    tag = uuid.uuid4().hex[:12]
    folder = ROOT / "exportaciones/operacion_privada" / ("retencion_" + tag)
    folder.mkdir(parents=True, exist_ok=False)
    protect_folder(folder)
    key = AESGCM.generate_key(bit_length=256)
    save_key(folder / "clave.dpapi.xml", key)
    files = {}
    for table, rows in data.items():
        name = table.lower() + ".json.aes"
        plain = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        entry = encrypt(folder, name, plain, key, tag)
        cipher = (folder / name).read_bytes()
        if hashlib.sha256(cipher).hexdigest() != entry["sha256"]:
            raise RuntimeError("Archivo privado incompleto.")
        restored = AESGCM(load_key(folder / "clave.dpapi.xml")).decrypt(
            base64.b64decode(entry["nonce"]),
            cipher,
            ("telecom-auth-v1:" + tag + ":" + name).encode(),
        )
        if restored != plain:
            raise RuntimeError("El archivo privado no recupera el contenido original.")
        files[name] = entry
    manifest = {
        "tag": tag,
        "schema": schema,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "ARCHIVO_VERIFICADO",
        "files": files,
        "policy_days": POLICY,
        "counts": report["counts"],
    }
    (folder / "manifiesto.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8", newline="\n"
    )
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {schema}.AUTH_MUTEX WHERE id=1 FOR UPDATE WAIT 5")
            cur.fetchone()
            if candidates(conn, schema, now) != data:
                raise RuntimeError("El conjunto cambió durante el archivo; no se purga.")
            for table, rows in data.items():
                if rows:
                    cur.executemany(
                        f"DELETE FROM {schema}.{table} WHERE id=:id",
                        [{"id": row["id"]} for row in rows],
                    )
        conn.commit()
        manifest["status"] = "ARCHIVADO_Y_PURGADO"
        report.update(status=manifest["status"], archive=str(folder), roundtrip_verified=True)
    except Exception:
        conn.rollback()
        manifest["status"] = "PURGA_CANCELADA"
        raise
    finally:
        (folder / "manifiesto.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8", newline="\n"
        )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    with oracle(admin=True) as conn:
        print(json.dumps(archive_and_prune(conn, "TELECOM_AUTH_OWNER", args.apply)))
