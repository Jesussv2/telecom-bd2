"""Recupera el paquete completo en cinco cuentas y una base nuevas; prueba y limpia."""

import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import time
import uuid

from scripts import respaldos as native
from scripts.fingerprints import source_snapshot, digest
from scripts.recovery_capture import permissions, OWNERS, ACCOUNTS, utc, source_digest
from scripts.recovery_crypto import open_bundle, unpack
from scripts.recovery_storage import create_stage, remove_stage
from scripts.respaldar_identidades import (
    TABLES as AUTH_TABLES,
    check_directory,
    server_write,
    server_read,
    server_remove,
)

SUFFIX = dict(zip(ACCOUNTS, ("B", "I", "O", "R", "A")))
ALLOWED_SYSTEM = {
    "CREATE SESSION",
    "CREATE TABLE",
    "CREATE VIEW",
    "CREATE PROCEDURE",
    "CREATE TRIGGER",
    "CREATE SEQUENCE",
}


def validate_permissions(meta):
    security = meta["permissions"]
    if set(security["oracle"]) != set(ACCOUNTS):
        raise ValueError("Cuentas Oracle incompletas.")
    for name, spec in security["oracle"].items():
        if spec["roles"] or any(
            priv not in ALLOWED_SYSTEM or option != "NO" for priv, option in spec["system"]
        ):
            raise ValueError("Privilegios de sistema inesperados.")
        if name not in OWNERS and spec["system"] != [["CREATE SESSION", "NO"]]:
            raise ValueError("La cuenta operativa tiene privilegios excesivos.")
        for owner, table, right, grantable in spec["objects"]:
            if name == native.SOURCE and (owner, table, right, grantable) in [
                ("SYS", "BD2_EXPORT_DIR", r, "NO") for r in ("READ", "WRITE")
            ]:
                continue
            tables = (
                native.TABLES if owner == OWNERS[0] else AUTH_TABLES if owner == OWNERS[1] else ()
            )
            if (
                table not in tables
                or right not in ("SELECT", "INSERT", "UPDATE", "DELETE")
                or grantable != "NO"
            ):
                raise ValueError("Permiso de objeto fuera del alcance de recuperación.")
    roles = {row["role"] for row in security["mongo_roles"]}
    if roles != {"telecom_crud", "telecom_web_operador", "telecom_web_lector"}:
        raise ValueError("Roles MongoDB inesperados.")
    for row in security["mongo_roles"]:
        if row["roles"] or row["db"] != native.DB:
            raise ValueError("Herencia de roles inesperada.")
        for p in row["privileges"]:
            resource = p["resource"]
            if (
                set(resource) != {"db", "collection"}
                or resource["db"] != native.DB
                or resource["collection"] not in ("", *native.COLLECTIONS)
            ):
                raise ValueError("Recurso MongoDB fuera de alcance.")
            if not set(p["actions"]) <= {
                "find",
                "insert",
                "update",
                "remove",
                "listCollections",
                "listIndexes",
            }:
                raise ValueError("Acción MongoDB inesperada.")
    if {r["user"] for r in security["mongo_users"]} != {
        "telecom_app",
        "telecom_lector",
    }:
        raise ValueError("Usuarios MongoDB inesperados.")
    for row in security["mongo_users"]:
        if row["db"] != native.DB or any(
            r["db"] != native.DB or r["role"] not in roles for r in row["roles"]
        ):
            raise ValueError("Usuario MongoDB fuera del alcance.")


def restore(path, evidence, key_file=None):
    # Autenticación e inventario completos ANTES de la primera conexión administrativa.
    files = open_bundle(path, key_file)
    meta = json.loads(files["metadata.json"])
    config = json.loads(files["configuracion.json"])
    code = unpack(files["codigo.zip"])
    validate_permissions(meta)
    if set(meta["oracle"]) != set(OWNERS) or set(meta["mongo"]) != set(native.COLLECTIONS):
        raise ValueError("Inventario de motores incompleto.")
    tag = uuid.uuid4().hex[:12]
    names = {s: native.ident("BD2_R_" + tag.upper() + "_" + s) for s in SUFFIX.values()}
    mapping = {source: names[suffix] for source, suffix in SUFFIX.items()}
    passwords = {suffix: "R" + secrets.token_hex(24) for suffix in names}
    dbname = "telecom_recovery_" + tag
    attempt = evidence / ("restauracion_" + tag)
    attempt.mkdir()
    private = create_stage(tag)
    tree = private / "codigo"
    tree.mkdir()
    for name, data in code.items():
        target = (tree / name).resolve()
        if not target.is_relative_to(tree.resolve()):
            raise ValueError("Ruta de código fuera del destino.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    archive = private / "mongo.archive.gz"
    archive.write_bytes(files["mongo.archive.gz"])
    report = {
        "status": "EN_PROCESO",
        "started_utc": utc(),
        "oracle": names,
        "mongo": dbname,
        "bundle_authenticated_before_ddl": True,
        "portable_key": key_file is not None,
        "code_archive_sha256": hashlib.sha256(files["codigo.zip"]).hexdigest(),
    }
    native.write_json(attempt / "resultado.json", report)
    created = []
    mongo_owned = False
    server_files = []
    with native.oracle(admin=True) as admin, native.mongo() as client:
        check_directory(admin)
        before = source_snapshot(admin, client)
        source_security = permissions(admin, client)
        try:
            # Rechaza cualquier destino preexistente ANTES de crear cuentas o importar.
            with admin.cursor() as cur:
                for name in names.values():
                    cur.execute("SELECT COUNT(*) FROM dba_users WHERE username=:n", n=name)
                    if cur.fetchone()[0]:
                        raise RuntimeError("El destino ya existe.")
                if dbname in client.list_database_names():
                    raise RuntimeError("El destino MongoDB ya existe.")
                for suffix, name in names.items():
                    space = "TELECOM_DATA" if suffix == "B" else "USERS"
                    locked = " ACCOUNT LOCK" if suffix in ("B", "I") else ""
                    cur.execute(
                        f'CREATE USER {name} IDENTIFIED BY "{passwords[suffix]}" DEFAULT TABLESPACE {space} QUOTA 100M ON {space}{locked}'
                    )
                    created.append(name)
            for index, source in enumerate(OWNERS):
                job = uuid.uuid4().hex[:12]
                dump, log = "auth_restore_" + job + ".dmp", "auth_imp_" + job + ".log"
                server_files.extend((dump, log))
                stem = "oracle" if index == 0 else "identidades"
                server_write(admin, dump, files[stem + ".dmp"])
                print("Restaurando " + source + " en " + mapping[source] + "…", flush=True)
                native.datapump(
                    admin,
                    "IMPORT",
                    dump,
                    log,
                    job,
                    target=mapping[source],
                    source=source,
                    directory="DATA_PUMP_DIR",
                )
                if re.search(rb"ORA-[0-9]{5}", server_read(admin, log)):
                    raise RuntimeError("Errores en la importación Oracle.")
                tables = native.TABLES if index == 0 else AUTH_TABLES
                if (
                    native.oracle_snapshot(admin, mapping[source], tables)
                    != meta["oracle"][source]["rows"]
                ):
                    raise RuntimeError("Los datos recuperados no coinciden.")
                if (
                    native.oracle_metadata(admin, mapping[source], tables)
                    != meta["oracle"][source]["structure"]
                ):
                    raise RuntimeError("Las restricciones o índices Oracle no coinciden.")
            mongo_owned = True
            native.mongo_tool(
                "mongorestore",
                [
                    "--archive=" + str(archive),
                    "--gzip",
                    "--nsInclude=" + native.DB + ".*",
                    "--nsFrom=" + native.DB + ".*",
                    "--nsTo=" + dbname + ".*",
                    "--stopOnError",
                ],
                private / "mongo_importacion.log",
            )
            if native.mongo_snapshot(client[dbname]) != meta["mongo"]:
                raise RuntimeError("Los documentos, validadores o índices MongoDB no coinciden.")
            report.update(
                oracle_rows_and_structure_equal=True,
                identity_rows_and_structure_equal=True,
                mongo_rows_validators_indexes_equal=True,
            )
            # Reproduce grants directos; no devuelve a la copia permisos sobre Data Pump.
            with admin.cursor() as cur:
                for source, spec in meta["permissions"]["oracle"].items():
                    dest = mapping[source]
                    for privilege, _ in spec["system"]:
                        cur.execute(f"GRANT {privilege} TO {dest}")
                    for owner, table, privilege, _ in spec["objects"]:
                        if owner in mapping:
                            cur.execute(
                                f"GRANT {privilege} ON {mapping[owner]}.{native.ident(table)} TO {dest}"
                            )
                # Fuente actual sin sesiones: agrega marcadores SOLO en la copia para
                # comprobar positivamente que una cookie y un lease no se reactivan.
                revoked_cookie = secrets.token_urlsafe(32)
                cur.execute(f"SELECT username FROM {names['I']}.AUTH_USERS FETCH FIRST 1 ROW ONLY")
                username = cur.fetchone()[0]
                now = time.time()
                cur.execute(
                    f"INSERT INTO {names['I']}.AUTH_SESSIONS VALUES (:token,:username,:csrf,:created,:expires,:seen)",
                    token=hashlib.sha256(revoked_cookie.encode()).hexdigest(),
                    username=username,
                    csrf=secrets.token_urlsafe(24),
                    created=now,
                    expires=now + 3600,
                    seen=now,
                )
                cur.execute(
                    f"INSERT INTO {names['I']}.AUTH_ATTEMPTS VALUES (:host,:started,1)",
                    host=hashlib.sha256(tag.encode()).hexdigest(),
                    started=now,
                )
                cur.execute(
                    f"INSERT INTO {names['I']}.AUTH_JOBS VALUES ('recovery_fixture',:holder,:expires)",
                    holder=str(uuid.uuid4()),
                    expires=now + 3600,
                )
                for table in ("AUTH_SESSIONS", "AUTH_ATTEMPTS", "AUTH_JOBS"):
                    cur.execute(f"DELETE FROM {names['I']}.{table}")
                admin.commit()
                for source, spec in meta["permissions"]["oracle"].items():
                    dest = mapping[source]
                    cur.execute(
                        "SELECT owner,table_name,privilege,grantable FROM dba_tab_privs WHERE grantee=:n ORDER BY owner,table_name,privilege",
                        n=dest,
                    )
                    actual = sorted([list(r) for r in cur])
                    expected = sorted(
                        [[mapping[o], t, p, g] for o, t, p, g in spec["objects"] if o in mapping]
                    )
                    if actual != expected:
                        raise RuntimeError("No se reprodujeron los permisos de objeto.")
                    cur.execute(
                        "SELECT privilege,admin_option FROM dba_sys_privs WHERE grantee=:n ORDER BY privilege",
                        n=dest,
                    )
                    if [list(r) for r in cur] != spec["system"]:
                        raise RuntimeError("No se reprodujeron los permisos de sistema.")
            db = client[dbname]
            for role in meta["permissions"]["mongo_roles"]:
                privileges = [
                    {
                        "resource": {**p["resource"], "db": dbname},
                        "actions": p["actions"],
                    }
                    for p in role["privileges"]
                ]
                db.command("createRole", role["role"], privileges=privileges, roles=[])
            for user in meta["permissions"]["mongo_users"]:
                suffix = "O" if user["user"] == "telecom_app" else "R"
                db.command(
                    "createUser",
                    user["user"],
                    pwd=passwords[suffix],
                    roles=[{"role": r["role"], "db": dbname} for r in user["roles"]],
                )
            restored_roles = db.command("rolesInfo", 1, showPrivileges=True)["roles"]
            expected_roles = [
                {
                    **r,
                    "db": dbname,
                    "privileges": [
                        {**p, "resource": {**p["resource"], "db": dbname}} for p in r["privileges"]
                    ],
                }
                for r in meta["permissions"]["mongo_roles"]
            ]
            if digest(
                [{k: r[k] for k in ("role", "db", "privileges", "roles")} for r in restored_roles]
            ) != digest(expected_roles):
                raise RuntimeError("No se reprodujeron los roles MongoDB.")
            report.update(
                oracle_grants_equal=True,
                mongo_roles_equal=True,
                previous_sessions_attempts_jobs_invalidated=True,
                owners_locked=True,
                database_passwords_rotated=True,
                directory_access_omitted=True,
            )
            # Comprueba el avance identity y restricciones antes del tráfico de aplicación.
            # Los propietarios siguen bloqueados; SYS apunta explícitamente al esquema nuevo.
            report["oracle_constraints_crud"] = native.oracle_probe(admin, names["B"])
            report["mongo_constraints_crud"] = native.mongo_probe(client, dbname)
            web = config["web"]
            configs = {}
            for role, suffix in (("operator", "O"), ("reader", "R")):
                configs[role] = {
                    **web["WEB_DB_CONFIG"][role],
                    "oracle_user": names[suffix],
                    "oracle_password": passwords[suffix],
                    "mongo_db": dbname,
                    "mongo_auth_source": dbname,
                    "mongo_password": passwords[suffix],
                }
            env = {
                k: v
                for k, v in os.environ.items()
                if k
                in (
                    "PATH",
                    "SYSTEMROOT",
                    "WINDIR",
                    "TEMP",
                    "TMP",
                    "USERPROFILE",
                    "TELECOM_FONT_DIR",
                )
            }
            env.update(
                WEB_DB_CONFIG=json.dumps(configs),
                WEB_LOGIN_CONFIG="{}",
                WEB_AUTH_CONFIG=json.dumps(
                    {
                        "user": names["A"],
                        "password": passwords["A"],
                        "dsn": os.environ["ORACLE_DSN"],
                    }
                ),
                TELECOM_ORACLE_SCHEMA=names["B"],
                TELECOM_AUTH_SCHEMA=names["I"],
                WEB_INTEGRITY_INTERVAL="0",
                TELECOM_LOG_DIR=str(private / "logs"),
                PYTHONIOENCODING="utf-8",
                PYTHONPATH=str(tree),
                TELECOM_RECOVERY_TAG=tag,
                TELECOM_REVOKED_TEST_COOKIE=revoked_cookie,
                TELECOM_RECOVERED_LOGINS=json.dumps(web["WEB_LOGIN_CONFIG"]),
            )
            with (private / "aplicacion.log").open("w", encoding="utf-8") as app_log:
                result = subprocess.run(
                    [sys.executable, "-m", "scripts.recovery_check"],
                    cwd=tree,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=app_log,
                    text=True,
                    encoding="utf-8",
                    timeout=150,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            if result.returncode:
                raise RuntimeError(
                    "Falló la comprobación de la aplicación recuperada; revisar el log privado."
                )
            report["application"] = json.loads(result.stdout)
            actual_rows = native.oracle_snapshot(admin, names["B"])
            for table in native.TABLES:
                if (
                    table != "AUDITORIA_WEB"
                    and actual_rows[table] != meta["oracle"][native.SOURCE]["rows"][table]
                ):
                    raise RuntimeError("La prueba alteró un registro recuperado de Oracle.")
            actual_mongo = native.mongo_snapshot(client[dbname])
            for collection in native.COLLECTIONS:
                if (
                    collection != "auditoria_web"
                    and actual_mongo[collection] != meta["mongo"][collection]
                ):
                    raise RuntimeError("La prueba alteró un documento recuperado.")
            with admin.cursor() as cur:
                cur.execute(
                    f"SELECT accion,COUNT(*) FROM {names['B']}.AUDITORIA_WEB WHERE usuario='recuperacion.operador' GROUP BY accion"
                )
                if dict(cur.fetchall()) != {"CREAR": 1, "EDITAR": 1, "ELIMINAR": 1}:
                    raise RuntimeError("No se recuperó la auditoría transaccional Oracle.")
            mongo_audit = list(
                client[dbname].auditoria_web.aggregate(
                    [
                        {"$match": {"usuario": "recuperacion.operador"}},
                        {"$group": {"_id": "$accion", "n": {"$sum": 1}}},
                    ]
                )
            )
            if {r["_id"]: r["n"] for r in mongo_audit} != {
                "CREAR": 1,
                "EDITAR": 1,
                "ELIMINAR": 1,
            }:
                raise RuntimeError("No se recuperó la auditoría transaccional MongoDB.")
            report.update(
                application_audits_verified_both_engines=True,
                recovered_business_unchanged_after_crud=True,
            )
            report.update(
                status="VERIFICADO", completed_utc=utc(), source_before=source_digest(before)
            )
        finally:
            cleanup_errors = []
            if mongo_owned:
                try:
                    db = client[dbname]
                    for user in ("telecom_app", "telecom_lector"):
                        if db.command("usersInfo", user)["users"]:
                            db.command("dropUser", user)
                    for role in (
                        "telecom_crud",
                        "telecom_web_operador",
                        "telecom_web_lector",
                    ):
                        if db.command("rolesInfo", role)["roles"]:
                            db.command("dropRole", role)
                    client.drop_database(dbname)
                except Exception:
                    cleanup_errors.append("mongo")
            with admin.cursor() as cur:
                for suffix in ("A", "O", "R", "I", "B"):
                    name = names[suffix]
                    if name in created:
                        try:
                            cur.execute(f"DROP USER {name} CASCADE")
                        except Exception:
                            cleanup_errors.append(name)
            try:
                server_remove(admin, server_files)
            except Exception:
                cleanup_errors.append("oracle_temporary_files")
            report["cleanup_errors"] = cleanup_errors
            report["destinations_removed"] = not cleanup_errors
            report["source_unchanged"] = (
                source_snapshot(admin, client) == before
                and permissions(admin, client) == source_security
            )
            if cleanup_errors or not report["source_unchanged"] or report["status"] != "VERIFICADO":
                report["status"] = "FALLIDO"
            if report["status"] == "VERIFICADO":
                remove_stage(private, tag)
            native.write_json(attempt / "resultado.json", report)
        if report["status"] != "VERIFICADO":
            raise RuntimeError("No se certificó la restauración y su limpieza.")
    return report
