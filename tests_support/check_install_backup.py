"""Restaura el corte real en cinco cuentas/base propias; verifica API y limpia."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts import respaldos as native
from scripts.fingerprints import source_snapshot
from scripts.install_bundle import read_bundle
from scripts.install_restore import require_empty, restore_business, verify_data
from tests_support.runner import Sandbox

ROOT = Path(__file__).resolve().parents[1]


def run(package):
    files = read_bundle(package)
    original_environment = dict(os.environ)
    base = ROOT / "tmp/install_backup_real"
    base.mkdir(parents=True, exist_ok=True)
    evidence = ROOT / "docs/validacion_instalar_respaldo.json"
    report = {
        "status": "EN_PROCESO",
        "second_machine_tested": False,
        "new_engine_installation_tested": False,
    }
    with tempfile.TemporaryDirectory(dir=base) as temporary:
        stage = Path(temporary) / "datos"
        for name, data in files.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        runtime = Path(temporary) / "runtime"
        (runtime / "config").mkdir(parents=True)
        with native.oracle(admin=True) as admin, native.mongo() as client:
            before = source_snapshot(admin, client)
            sandbox = Sandbox(admin, client, 2)
            try:
                with admin.cursor() as cur:
                    for suffix, name in sandbox.names.items():
                        cur.execute("SELECT COUNT(*) FROM dba_users WHERE username=:n", n=name)
                        if cur.fetchone()[0]:
                            raise RuntimeError("La cuenta de ensayo ya existe.")
                        space = "TELECOM_DATA" if suffix == "B" else "USERS"
                        locked = " ACCOUNT LOCK" if suffix in ("B", "I") else ""
                        cur.execute(
                            f'CREATE USER {name} IDENTIFIED BY "{sandbox.passwords[suffix]}" DEFAULT TABLESPACE {space} QUOTA 100M ON {space}{locked}'
                        )
                        sandbox.created.append(name)
                        if not locked:
                            cur.execute(f"GRANT CREATE SESSION TO {name}")
                if sandbox.dbname in client.list_database_names():
                    raise RuntimeError("La base de ensayo ya existe.")
                sandbox.mongo_created = True
                os.environ["TELECOM_RUNTIME_ROOT"] = str(runtime)
                restored = restore_business(
                    stage, admin, client, sandbox.names["B"], sandbox.dbname, runtime / "logs"
                )
                report["native_restore_status"] = restored["status"]
                try:
                    require_empty(admin, client, sandbox.names["B"], sandbox.dbname)
                except ValueError:
                    report["existing_destination_rejected"] = True
                else:
                    raise RuntimeError("Se permitió reutilizar el destino ocupado.")
                from web_api.identity import DDL

                with admin.cursor() as cur:
                    owner, auth = sandbox.names["B"], sandbox.names["I"]
                    for table in native.TABLES:
                        rights = (
                            "SELECT"
                            if table == "UBIGEO_PERU"
                            else "SELECT,INSERT"
                            if table == "AUDITORIA_WEB"
                            else "SELECT,INSERT,UPDATE,DELETE"
                        )
                        cur.execute(f"GRANT {rights} ON {owner}.{table} TO {sandbox.names['O']}")
                        cur.execute(f"GRANT SELECT ON {owner}.{table} TO {sandbox.names['R']}")
                    for sql in DDL:
                        cur.execute(re.sub(r"\bauth_(\w+)", auth + r".auth_\1", sql))
                    cur.execute(f"INSERT INTO {auth}.AUTH_MUTEX VALUES (1)")
                    for table, rights in (
                        ("USERS", "SELECT,INSERT,UPDATE"),
                        ("SESSIONS", "SELECT,INSERT,UPDATE,DELETE"),
                        ("ATTEMPTS", "SELECT,INSERT,UPDATE,DELETE"),
                        ("EVENTS", "SELECT,INSERT"),
                        ("RUNS", "SELECT,INSERT"),
                        ("JOBS", "SELECT,INSERT,UPDATE,DELETE"),
                        ("MUTEX", "SELECT,UPDATE"),
                    ):
                        cur.execute(
                            f"GRANT {rights} ON {auth}.AUTH_{table} TO {sandbox.names['A']}"
                        )
                    admin.commit()
                db = client[sandbox.dbname]
                privileges = [
                    {
                        "resource": {"db": db.name, "collection": n},
                        "actions": ["find", "insert", "update", "remove", "listIndexes"],
                    }
                    for n in native.COLLECTIONS[:6]
                ]
                privileges.extend(
                    [
                        {
                            "resource": {"db": db.name, "collection": "auditoria_web"},
                            "actions": ["find", "insert", "listIndexes"],
                        },
                        {
                            "resource": {"db": db.name, "collection": ""},
                            "actions": ["listCollections"],
                        },
                    ]
                )
                db.command("createRole", "test_operator", privileges=privileges, roles=[])
                db.command(
                    "createUser",
                    "test_operator",
                    pwd=sandbox.passwords["O"],
                    roles=["test_operator"],
                )
                db.command("createUser", "test_reader", pwd=sandbox.passwords["R"], roles=["read"])
                sandbox.configure_environment()
                os.environ["WEB_LOGIN_CONFIG"] = json.dumps(
                    {
                        "fabrizio.prueba": {
                            "password": "Prueba-" + secrets.token_hex(20),
                            "display": "Cuenta de ensayo aislada",
                            "role": "operator",
                            "admin": True,
                            "must_change": True,
                        }
                    }
                )
                os.environ["TELECOM_LOG_DIR"] = str(runtime / "logs")
                child = subprocess.run(
                    [sys.executable, "-m", "tests_support.install_backup_app"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=120,
                )
                if child.returncode:
                    # La salida del hijo solo contiene el resultado sanitizado; no credenciales.
                    raise RuntimeError("La API del ensayo falló: " + child.stdout[-1000:])
                report["application"] = json.loads(child.stdout.strip().splitlines()[-1])
                report["oracle_constraint_checks"] = len(native.oracle_probe(admin, owner))
                report["mongo_constraint_checks"] = len(native.mongo_probe(client, db.name))
                verify_data(files, admin, client, owner, db.name)
                report["rows_and_structure_equal_after_tests"] = True
                report["status"] = "VERIFICADO"
            except Exception as exc:
                report.update(status="FALLIDO", error_type=type(exc).__name__)
                raise
            finally:
                sandbox.close()
                os.environ.clear()
                os.environ.update(original_environment)
                report["source_unchanged"] = source_snapshot(admin, client) == before
                report["temporary_destinations_removed"] = True
                if not report["source_unchanged"]:
                    report["status"] = "FALLIDO"
                native.write_json(evidence, report)
    if report["status"] != "VERIFICADO":
        raise RuntimeError("No se verificó la instalación desde respaldo.")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    run(args.package)
