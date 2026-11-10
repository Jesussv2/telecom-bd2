"""Importa el respaldo académico únicamente sobre destinos nuevos y vacíos."""

import json
import os
import re
import shutil
import uuid
from pathlib import Path

from scripts import respaldos as native
from scripts.install_bundle import read_bundle, staged_bundle, summary
from scripts.respaldar_identidades import server_write, server_read, server_remove


def require_empty(admin, client, owner, dbname):
    owner = native.ident(owner)
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", dbname):
        raise ValueError("Nombre de base de destino inválido.")
    with admin.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dba_users WHERE username=:owner", owner=owner)
        if cur.fetchone()[0] != 1:
            raise ValueError("El propietario nuevo no está preparado.")
        cur.execute("SELECT COUNT(*) FROM dba_objects WHERE owner=:owner", owner=owner)
        if cur.fetchone()[0] or client[dbname].list_collection_names():
            raise ValueError("Los destinos contienen objetos; no se sobrescriben.")


def verify_data(files, admin, client, owner, dbname):
    for actual, expected in (
        (native.oracle_snapshot(admin, owner), "metadatos/oracle_datos.json"),
        (native.oracle_metadata(admin, owner), "metadatos/oracle_estructura.json"),
        (native.mongo_snapshot(client[dbname]), "metadatos/mongodb.json"),
    ):
        if actual != json.loads(files[expected]):
            raise RuntimeError(
                "Los datos o la estructura restaurados no coinciden con el respaldo."
            )


def restore_business(path, admin, client, owner, dbname, logs):
    # Verificación íntegra y rechazo de ambos destinos antes de crear el primer objeto.
    files = read_bundle(path)
    require_empty(admin, client, owner, dbname)
    if not shutil.which("mongorestore"):
        raise RuntimeError("Falta mongorestore de MongoDB Database Tools en PATH.")
    logs.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:12]
    dump, log = "auth_install_" + tag + ".dmp", "auth_install_" + tag + ".log"
    report = {
        **summary(files),
        "status": "RESTAURANDO",
        "oracle_target": owner,
        "mongo_target": dbname,
    }
    report_path = logs / "restauracion.json"
    native.write_json(report_path, report)
    try:
        server_write(admin, dump, files["oracle/telecom.dmp"])
        native.datapump(admin, "IMPORT", dump, log, tag, target=owner, directory="DATA_PUMP_DIR")
        log_path = logs / "oracle_importacion.log"
        log_path.write_bytes(server_read(admin, log))
        native.check_pump_log(log_path)
        # El archivo académico no contiene usuarios, grants ni identidades de acceso.
        native.mongo_tool(
            "mongorestore",
            [
                "--archive=" + str(Path(path) / "mongodb/telecom.archive.gz"),
                "--gzip",
                *("--nsInclude=" + native.DB + "." + name for name in native.COLLECTIONS),
                "--nsFrom=" + native.DB + ".*",
                "--nsTo=" + dbname + ".*",
                "--stopOnError",
            ],
            logs / "mongo_importacion.log",
        )
        verify_data(files, admin, client, owner, dbname)
        report.update(status="NEGOCIO_RESTAURADO", rows_and_structure_equal=True)
    except Exception as exc:
        report.update(
            status="FALLIDO", error_type=type(exc).__name__, automatic_retry_allowed=False
        )
        raise
    finally:
        native.write_json(report_path, report)
        server_remove(admin, [dump, log])
    return report


def restore_new_installation():
    path, _ = staged_bundle()
    from app.runtime import runtime_root

    with native.oracle(admin=True) as admin, native.mongo() as client:
        with admin.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM dba_users WHERE username IN ('TELECOM_AUTH_OWNER','TELECOM_AUTH','TELECOM_APP','TELECOM_LECTOR')"
            )
            if cur.fetchone()[0]:
                raise ValueError(
                    "Ya existen cuentas de aplicación: se rechaza la recuperación inicial."
                )
        return restore_business(
            path, admin, client, native.SOURCE, native.DB, runtime_root() / "logs/installation"
        )


def verify_new_installation():
    """Después de los grants auxiliares, confirma la misma muestra y lectura operativa."""
    path, files = staged_bundle()
    from app.runtime import runtime_root
    from web_api.services import WebService

    with native.oracle(admin=True) as admin, native.mongo() as client:
        verify_data(files, admin, client, native.SOURCE, native.DB)
        probes = native.oracle_probe(admin, native.SOURCE) + native.mongo_probe(client, native.DB)
        verify_data(files, admin, client, native.SOURCE, native.DB)
    configs = json.loads(os.environ["WEB_DB_CONFIG"])
    for role, config in configs.items():
        service = WebService(config, readonly=role == "reader")
        try:
            service.dashboard()
            if not service.get("CLIENTE", 1):
                raise RuntimeError("La cuenta operativa no puede leer los datos recuperados.")
        finally:
            service.close()
    result = {
        **summary(files),
        "status": "DATOS_Y_ACCESOS_VERIFICADOS",
        "probe_count": len(probes),
        "identity_restored": False,
    }
    native.write_json(runtime_root() / "logs/installation/verificacion.json", result)
    return result
