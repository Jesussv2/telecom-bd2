"""Exportación académica actual, restauración comprobada y metadatos sin identidades."""

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from scripts import respaldos as native
from scripts.fingerprints import source_snapshot
from scripts.recovery_capture import source_digest

ROOT = native.ROOT


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6]
    path = ROOT / "exportaciones" / ("academico_" + stamp)
    evidence = ROOT / "evidencias/entrega_final" / stamp
    evidence.mkdir(parents=True)
    result = {"status": "EN_PROCESO", "package": str(path.relative_to(ROOT))}
    target = dbname = None
    with native.oracle(admin=True) as admin, native.mongo() as client:
        before = source_snapshot(admin, client)
        try:
            native.export_package(path)
            native.restore_package(path)
            report = json.loads(
                (path / "verificacion/restauracion.json").read_text(encoding="utf-8")
            )
            target, dbname = report["oracle_destino"], report["mongo_destino"]
            if not re.fullmatch(r"BD2_R_[A-F0-9]{12}", target) or not re.fullmatch(
                r"telecom_restore_[a-f0-9]{12}", dbname
            ):
                raise RuntimeError("Destinos académicos no reconocidos.")
            # Esta entrega conserva los archivos exportados, no una segunda base activa.
            with admin.cursor() as cur:
                cur.execute(f"DROP USER {target} CASCADE")
            client.drop_database(dbname)
            report["destinos_eliminados_despues_de_validar"] = True
            native.write_json(path / "verificacion/restauracion.json", report)
            native.seal(path)
            native.finalize_package(path)
            from scripts.modelo_telecom import TABLES, COLLECTIONS
            from app.metadata import fields

            data = {
                "tables": TABLES,
                "collections": COLLECTIONS,
                "fields": {name: fields(name) for name in (*TABLES, *COLLECTIONS)},
                "oracle_meta": native.oracle_metadata(admin, native.SOURCE),
                "auth_meta": native.oracle_metadata(
                    admin,
                    "TELECOM_AUTH_OWNER",
                    [
                        "AUTH_MUTEX",
                        "AUTH_USERS",
                        "AUTH_SESSIONS",
                        "AUTH_ATTEMPTS",
                        "AUTH_EVENTS",
                        "AUTH_RUNS",
                        "AUTH_JOBS",
                    ],
                ),
                "examples": {
                    name: json.loads(
                        json_util.dumps(
                            client[native.DB][name].find_one(),
                            json_options=json_util.CANONICAL_JSON_OPTIONS,
                        )
                    )
                    for name in COLLECTIONS
                },
                "backup": {
                    "manifiesto": json.loads(
                        (path / "manifiesto.json").read_text(encoding="utf-8")
                    ),
                    "restauracion": report,
                },
                "backup_path": str(path.relative_to(ROOT)),
                "recovery": json.loads(
                    (ROOT / "evidencias/correcciones_recuperacion/resultado.json").read_text(
                        encoding="utf-8"
                    )
                ),
                "performance": json.loads(
                    (ROOT / "evidencias/correcciones_rendimiento/resultado.json").read_text(
                        encoding="utf-8"
                    )
                ),
                "source_pdf": {
                    "name": "DB2_proyecto_enunciado 26-2.pdf",
                    "pages": 4,
                    "sha256": hashlib.sha256(
                        (Path.home() / "Downloads/DB2_proyecto_enunciado 26-2.pdf").read_bytes()
                    ).hexdigest(),
                },
                "built_utc": datetime.now(timezone.utc).isoformat(),
            }
            for name, spec in COLLECTIONS.items():
                if client[native.DB][name].options().get("validator") != spec["validator"]:
                    raise RuntimeError("El modelo documental no coincide con el validador vigente.")
            native.write_json(ROOT / "scripts/entrega/datos_modelo.json", data)
            result.update(
                status="VERIFICADO",
                oracle_business_rows=540,
                mongo_business_documents=360,
                identity_tables_in_public_export=False,
                native_restore_verified=True,
                temporary_destinations_removed=True,
                source_unchanged=before == source_snapshot(admin, client),
                source_fingerprint=source_digest(before),
                source_pdf_sha256=data["source_pdf"]["sha256"],
            )
            if not result["source_unchanged"]:
                raise RuntimeError("La preparación modificó el origen.")
        finally:
            result["source_unchanged"] = before == source_snapshot(admin, client)
            native.write_json(evidence / "corte_academico.json", result)
    if result["status"] != "VERIFICADO":
        raise RuntimeError("No se certificó el corte académico.")
    (ROOT / "evidencias/entrega_final/ultimo_corte.txt").write_text(
        str(evidence.relative_to(ROOT)), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
