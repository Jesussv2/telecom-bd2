"""Captura coordinada de negocio, identidades, permisos y configuración privada."""

import base64
import hashlib
import json
import os
import re
import subprocess
import uuid
from datetime import datetime, timezone

import oracledb

from app.runtime import runtime_root
from scripts import respaldos as native
from scripts.desktop_config import powershell
from scripts.fingerprints import source_snapshot
from scripts.private_crypto import protect_folder
from scripts.recovery_crypto import pack, seal, canonical
from scripts.recovery_storage import create_stage, remove_stage
from scripts.respaldar_identidades import (
    TABLES as AUTH_TABLES,
    check_directory,
    server_read,
    server_remove,
)

ROOT = native.ROOT
OWNERS = (native.SOURCE, "TELECOM_AUTH_OWNER")
ACCOUNTS = (*OWNERS, "TELECOM_APP", "TELECOM_LECTOR", "TELECOM_AUTH")


def utc():
    return datetime.now(timezone.utc).isoformat()


def source_digest(snapshot):
    """Incluye valores anidados: iterar un dict resumiría únicamente sus claves."""
    return hashlib.sha256(canonical(snapshot)).hexdigest()


def permissions(admin, client):
    result = {"oracle": {}}
    with admin.cursor() as cur:
        for name in ACCOUNTS:
            cur.execute(
                "SELECT account_status,default_tablespace,temporary_tablespace,profile FROM dba_users WHERE username=:n",
                n=name,
            )
            account = cur.fetchone()
            if not account:
                raise RuntimeError("Falta una cuenta requerida.")
            cur.execute(
                "SELECT privilege,admin_option FROM dba_sys_privs WHERE grantee=:n ORDER BY privilege",
                n=name,
            )
            system = [list(row) for row in cur]
            cur.execute(
                "SELECT granted_role,admin_option,default_role FROM dba_role_privs WHERE grantee=:n ORDER BY granted_role",
                n=name,
            )
            roles = [list(row) for row in cur]
            cur.execute(
                "SELECT owner,table_name,privilege,grantable FROM dba_tab_privs WHERE grantee=:n ORDER BY owner,table_name,privilege",
                n=name,
            )
            objects = [list(row) for row in cur]
            result["oracle"][name] = {
                "account": list(account),
                "system": system,
                "roles": roles,
                "objects": objects,
            }
    db = client[native.DB]
    result["mongo_roles"] = [
        {k: r[k] for k in ("role", "db", "privileges", "roles")}
        for r in db.command("rolesInfo", 1, showPrivileges=True)["roles"]
    ]
    result["mongo_users"] = [
        {k: r[k] for k in ("user", "db", "roles")}
        for r in db.command("usersInfo", 1, showCredentials=False)["users"]
    ]
    return result


def configuration():
    env = dict(os.environ, BD2_CAPTURE_CONFIG=str(runtime_root() / "config"))
    # DPAPI se abre exclusivamente en memoria. La salida se cifra antes de guardarla.
    raw = powershell(
        """$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$credentials=Import-Clixml -LiteralPath (Join-Path $env:BD2_CAPTURE_CONFIG 'credentials.xml')
$out=@{};foreach($p in $credentials.PSObject.Properties){if($p.Value -is [Security.SecureString]){$out[$p.Name]=[Net.NetworkCredential]::new('', $p.Value).Password}else{$out[$p.Name]=$p.Value}}
[Console]::Write(($out | ConvertTo-Json -Compress -Depth 8))
""",
        env,
    )
    files = {}
    for path in (runtime_root() / "config").iterdir():
        if path.is_file() and path.suffix.lower() in (
            ".json",
            ".cfg",
            ".yaml",
            ".yml",
            ".key",
        ):
            files[path.name] = base64.b64encode(path.read_bytes()).decode()
    # También conserva el keyFile si está en una subcarpeta de config.
    for path in (runtime_root() / "config").rglob("*key*"):
        if path.is_file() and path.name != "credentials.xml":
            files[path.relative_to(runtime_root() / "config").as_posix()] = base64.b64encode(
                path.read_bytes()
            ).decode()
    return json.dumps(
        {
            "credentials": json.loads(raw),
            "runtime_files_base64": files,
            "web": {
                k: json.loads(os.environ[k])
                for k in ("WEB_DB_CONFIG", "WEB_LOGIN_CONFIG", "WEB_AUTH_CONFIG")
            },
            "environment": {
                k: os.environ.get(k)
                for k in (
                    "WEB_INTEGRITY_INTERVAL",
                    "TELECOM_WEB_PORT",
                    "ORACLE_DSN",
                    "MONGO_PORT",
                )
            },
        },
        ensure_ascii=False,
    ).encode()


def code_archive():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = {}
    for name in names:
        if not name or name.startswith(("evidencias/", ".agents/", ".codex/")):
            continue
        file = (ROOT / name).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            raise ValueError("Ruta de código inválida.")
        files[name] = file.read_bytes()
    # Incluye la implementación de este bloque aun antes de su primer commit.
    for name in (
        "recovery_crypto.py",
        "recovery_capture.py",
        "recovery_restore.py",
        "recovery_check.py",
        "recovery_storage.py",
        "recuperacion_operativa.py",
        "Recuperacion-Operativa.ps1",
    ):
        files["scripts/" + name] = (ROOT / "scripts" / name).read_bytes()
    for path in (ROOT / "web/dist").rglob("*"):
        if path.is_file():
            files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    if "web/dist/index.html" not in files:
        raise RuntimeError("Falta compilar la interfaz para el respaldo.")
    return pack(files)


def capture(folder, evidence):
    tag = uuid.uuid4().hex[:12]
    path = folder / (
        "operativo_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + tag
    )
    path.mkdir(parents=True, exist_ok=False)
    protect_folder(path)
    scratch = create_stage(tag)
    archive = scratch / "mongo.archive.gz"
    log = scratch / "mongo.log"
    files = {"codigo.zip": code_archive()}
    report = {
        "status": "EN_PROCESO",
        "package": str(path.relative_to(ROOT)),
        "tag": tag,
        "started_utc": utc(),
    }
    native.write_json(evidence / "captura.json", report)
    locked = False
    server_files = []
    with native.oracle(admin=True) as guard, native.mongo() as client:
        check_directory(guard)
        if client.admin.command("currentOp").get("fsyncLock"):
            raise RuntimeError("MongoDB tiene un bloqueo ajeno; no se interviene.")
        before = source_snapshot(guard, client)
        security = permissions(guard, client)
        try:
            with guard.cursor() as cur:
                for owner, tables in (
                    (OWNERS[0], native.TABLES),
                    (OWNERS[1], AUTH_TABLES),
                ):
                    for table in tables:
                        cur.execute(f"LOCK TABLE {owner}.{table} IN SHARE MODE NOWAIT")
            client.admin.command({"fsync": 1, "lock": True})
            locked = True
            report["cut_started_utc"] = utc()
            with native.oracle(admin=True) as writer, writer.cursor() as probe:
                blocked = 0
                for owner, table in ((OWNERS[0], "CLIENTE"), (OWNERS[1], "AUTH_USERS")):
                    try:
                        probe.execute(f"LOCK TABLE {owner}.{table} IN ROW EXCLUSIVE MODE NOWAIT")
                    except oracledb.DatabaseError as exc:
                        if exc.args[0].code != 54:
                            raise
                        blocked += 1
                    else:
                        raise RuntimeError("El corte no bloquea escrituras Oracle.")
                report["oracle_write_locks_proved"] = blocked
            report["mongo_fsync_lock_proved"] = bool(
                client.admin.command("currentOp").get("fsyncLock")
            )
            if not report["mongo_fsync_lock_proved"]:
                raise RuntimeError("El bloqueo MongoDB no está activo.")
            native.write_json(evidence / "captura.json", report)
            with guard.cursor() as cur:
                cur.execute("SELECT current_scn FROM v$database")
                scn = cur.fetchone()[0]
                cur.execute("SELECT banner_full FROM v$version WHERE banner_full LIKE 'Oracle%'")
                version = cur.fetchone()[0]
            meta = {
                "fingerprint": before,
                "permissions": security,
                "oracle": {},
                "mongo": native.mongo_snapshot(client[native.DB]),
                "cut": {"start": report["cut_started_utc"], "scn": scn},
                "versions": {
                    "oracle": version,
                    "mongo": client.server_info()["version"],
                },
            }
            for index, (owner, tables) in enumerate(
                ((OWNERS[0], native.TABLES), (OWNERS[1], AUTH_TABLES))
            ):
                meta["oracle"][owner] = {
                    "rows": native.oracle_snapshot(guard, owner, tables),
                    "structure": native.oracle_metadata(guard, owner, tables),
                }
                job = tag if index == 0 else uuid.uuid4().hex[:12]
                dump, pump_log = "auth_exp_" + job + ".dmp", "auth_exp_" + job + ".log"
                server_files.extend((dump, pump_log))
                print("Exportando " + owner + " en el corte coordinado…", flush=True)
                with native.oracle(admin=True) as exporter:
                    native.datapump(
                        exporter,
                        "EXPORT",
                        dump,
                        pump_log,
                        job,
                        scn=scn,
                        source=owner,
                        directory="DATA_PUMP_DIR",
                    )
                data, log_data = server_read(guard, dump), server_read(guard, pump_log)
                if re.search(rb"ORA-[0-9]{5}", log_data):
                    raise RuntimeError("La exportación Oracle contiene errores.")
                stem = "oracle" if index == 0 else "identidades"
                files[stem + ".dmp"], files[stem + ".log"] = data, log_data
            native.mongo_tool(
                "mongodump",
                ["--db=" + native.DB, "--archive=" + str(archive), "--gzip"],
                log,
            )
            files["mongo.archive.gz"], files["mongo.log"] = (
                archive.read_bytes(),
                log.read_bytes(),
            )
            files["configuracion.json"] = configuration()
            if source_snapshot(guard, client) != before or permissions(guard, client) != security:
                raise RuntimeError("Cambió el origen durante el corte.")
            meta["cut"]["end"] = utc()
            files["metadata.json"] = json.dumps(meta, ensure_ascii=False).encode()
            key_file = seal(
                path,
                files,
                {"tag": tag, "created_utc": utc(), "scn": scn},
                runtime_root() / "config/recovery-keys",
            )
            report.update(
                status="CAPTURADO",
                cut_ended_utc=meta["cut"]["end"],
                oracle_scn=scn,
                oracle_business_rows=sum(
                    meta["oracle"][OWNERS[0]]["rows"][t]["filas"] for t in native.TABLES[:9]
                ),
                mongo_business_rows=sum(
                    meta["mongo"][t]["documentos"] for t in native.COLLECTIONS[:6]
                ),
                identity_rows={t: r["filas"] for t, r in meta["oracle"][OWNERS[1]]["rows"].items()},
                source_fingerprint=source_digest(before),
                source_unchanged=True,
                key_separate=True,
                decryption_dpapi_and_portable_verified=True,
                code_sha256=hashlib.sha256(files["codigo.zip"]).hexdigest(),
            )
        finally:
            # Cada liberación se intenta aun si falla la anterior.
            try:
                if locked:
                    result = client.admin.command("fsyncUnlock")
                    report["mongo_unlocked"] = result.get("lockCount", 0) == 0
            finally:
                guard.rollback()
                report["oracle_locks_released"] = True
                try:
                    server_remove(guard, server_files)
                    report["oracle_temporary_files_removed"] = True
                finally:
                    remove_stage(scratch, tag)
                    if report["status"] != "CAPTURADO":
                        report["status"] = "FALLIDO"
                    native.write_json(evidence / "captura.json", report)
        if source_snapshot(guard, client) != before or permissions(guard, client) != security:
            raise RuntimeError("La captura dejó cambios en el origen.")
    if not report.get("mongo_unlocked"):
        raise RuntimeError("Debe revisarse la liberación del bloqueo MongoDB.")
    (folder / "ultimo.txt").write_text(str(path), encoding="utf-8")
    return path, key_file
