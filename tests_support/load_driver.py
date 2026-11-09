"""Ejecutor de carga: crea destinos propios, usa HTTP real y verifica el origen completo."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import secrets
import socket
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import httpx
import oracledb
import psutil
from pymongo import MongoClient
from scripts.fingerprints import source_snapshot, digest
from tests_support.runner import Sandbox, child_environment
from tests_support.load_http import run_cell, TARGETS
from tests_support.load_resources import Sampler

ROOT = Path(__file__).resolve().parents[1]


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def business(admin, client, sandbox):
    from scripts.modelo_telecom import TABLES, COLLECTIONS

    result = {}
    with admin.cursor() as cur:
        for name in TABLES:
            cur.execute(f"SELECT * FROM {sandbox.names['B']}.{name}")
            rows = cur.fetchall()
            result[name] = {"count": len(rows), "hash": digest(rows)}
    for name in COLLECTIONS:
        rows = list(client[sandbox.dbname][name].find())
        result[name] = {"count": len(rows), "hash": digest(rows)}
    return result


def audit_counts(admin, client, sandbox):
    result = Counter()
    with admin.cursor() as cur:
        cur.execute(
            f"SELECT entidad,accion,usuario,COUNT(*) FROM {sandbox.names['B']}.AUDITORIA_WEB GROUP BY entidad,accion,usuario"
        )
        for entity, action, actor, count in cur:
            result[entity, action, actor] += count
    for row in client[sandbox.dbname].auditoria_web.aggregate(
        [{"$group": {"_id": {"e": "$entidad", "a": "$accion", "u": "$usuario"}, "n": {"$sum": 1}}}]
    ):
        key = row["_id"]
        result[key["e"], key["a"], key["u"]] += row["n"]
    return result


def query_plans(admin, client, sandbox):
    result = {"oracle": [], "mongo": []}
    with admin.cursor() as cur:
        cur.execute(
            "SELECT sql_id,child_number,executions,elapsed_time/1000,buffer_gets,disk_reads,rows_processed,sql_text FROM v$sql WHERE parsing_schema_name IN (:a,:b,:c) AND executions>0 ORDER BY elapsed_time DESC FETCH FIRST 12 ROWS ONLY",
            a=sandbox.names["A"],
            b=sandbox.names["O"],
            c=sandbox.names["R"],
        )
        queries = cur.fetchall()
        for ident, child, executions, elapsed, gets, reads, rows, sql in queries:
            cur.execute(
                "SELECT operation,options,object_name,cardinality FROM v$sql_plan WHERE sql_id=:id AND child_number=:child ORDER BY id",
                id=ident,
                child=child,
            )
            result["oracle"].append(
                {
                    "sql_id": ident,
                    "executions": executions,
                    "elapsed_total_ms": elapsed,
                    "buffer_gets": gets,
                    "disk_reads": reads,
                    "rows": rows,
                    "sql": sql,
                    "plan": [
                        {"operation": op, "options": opt, "object": obj, "estimated_rows": card}
                        for op, opt, obj, card in cur
                    ],
                }
            )
    for name, query, sort in [
        ("consumos_servicio", {"id_linea": 1}, {"fecha": -1}),
        ("registros_conexion", {"id_linea": 1}, {"inicio": -1}),
        ("logs_tecnicos", {}, {"_id": -1}),
    ]:
        value = client[sandbox.dbname].command(
            "explain",
            {"find": name, "filter": query, "sort": sort, "limit": 20},
            verbosity="executionStats",
        )
        stats = value["executionStats"]
        result["mongo"].append(
            {
                "collection": name,
                "query": query,
                "sort": sort,
                "returned": stats["nReturned"],
                "docs_examined": stats["totalDocsExamined"],
                "keys_examined": stats["totalKeysExamined"],
                "execution_ms": stats["executionTimeMillis"],
                "winning_plan": value["queryPlanner"]["winningPlan"],
            }
        )
    return result


def run_volume(admin, client, admin_config, records, users, duration, warmup, folder, report):
    sandbox = Sandbox(admin, client, 2, records=records)
    process = None
    log = None
    target = folder / str(records)
    target.mkdir()
    destination = {
        "tag": sandbox.tag,
        "oracle": sandbox.names,
        "mongo": sandbox.dbname,
        "cleaned": False,
    }
    report.setdefault("destinations", []).append(destination)
    write(folder / "resultado.json", report)
    created = time.perf_counter()
    try:
        sandbox.create()
        accounts = {
            f"carga.{i:02d}": {
                "password": "Prueba-" + secrets.token_hex(20),
                "role": "operator",
                "display": f"Persona de carga {i + 1}",
                "admin": i == 0,
            }
            for i in range(10)
        }
        os.environ["WEB_LOGIN_CONFIG"] = json.dumps(accounts)
        with admin.cursor() as cur:
            cur.callproc("DBMS_STATS.GATHER_SCHEMA_STATS", [sandbox.names["B"]])
        initial = business(admin, client, sandbox)
        if {v["count"] for v in initial.values()} != {records}:
            raise RuntimeError("Volumen preparado incorrecto")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        env = dict(
            child_environment(),
            TELECOM_WEB_PORT=str(port),
            TELECOM_LOG_DIR=str(target / "logs"),
            WEB_INTEGRITY_INTERVAL="900",
            TELECOM_LOAD_PROFILE="1",
        )
        base = f"http://127.0.0.1:{port}"
        log = (target / "supervisor.log").open("w", encoding="utf-8")
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "scripts.supervisor",
                "--folder",
                str(target),
                "--port",
                str(port),
            ],
            cwd=ROOT,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        with httpx.Client(base_url=base, trust_env=False, timeout=0.5) as http:
            for _ in range(120):
                if process.poll() is not None:
                    raise RuntimeError(
                        "Terminó el supervisor antes de preparar el servidor de carga"
                    )
                try:
                    if http.get("/api/ready").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError("El servidor de carga no quedó preparado")
        volume = {
            "records_per_entity": records,
            "total_records": records * 15,
            "preparation_seconds": round(time.perf_counter() - created, 2),
            "cells": [],
            "data_fingerprints": initial,
        }
        report["volumes"].append(volume)
        write(folder / "resultado.json", report)
        for count in users:
            print(
                f"CARGA_INICIO registros={records} usuarios={count} duracion={duration}s",
                flush=True,
            )
            before = audit_counts(admin, client, sandbox)
            sampler = Sampler(
                process.pid,
                admin_config,
                sandbox.names,
                target / f"{records}_{count}_resources.jsonl",
            )
            cell = run_cell(base, accounts, records, count, duration, warmup, target, sampler)
            after = audit_counts(admin, client, sandbox)
            expected = Counter(
                {(r["entity"], r["action"], r["actor"]): r["count"] for r in cell.pop("journal")}
            )
            cell["audit_exact"] = after == before + expected
            cell["accepted_writes"] = sum(expected.values())
            cell["business_unchanged"] = business(admin, client, sandbox) == initial
            cell["passed"] = (
                cell["passed"]
                and cell["audit_exact"]
                and cell["business_unchanged"]
                and not cell["resources"]["sampling_errors"]
            )
            cell["query_plans_file"] = f"{records}/planes_{count}.json"
            write(target / f"planes_{count}.json", query_plans(admin, client, sandbox))
            volume["cells"].append(cell)
            write(target / f"usuarios_{count}.json", cell)
            write(folder / "resultado.json", report)
            print(
                json.dumps(
                    {
                        "cell": f"{records}/{count}",
                        "requests": cell["requests"],
                        "unexpected": cell["unexpected_errors"],
                        "passed": cell["passed"],
                        "failed_operations": [
                            r["operation"] for r in cell["operations"] if not r["passed"]
                        ],
                        "audit_exact": cell["audit_exact"],
                        "business_unchanged": cell["business_unchanged"],
                    }
                ),
                flush=True,
            )
            if (
                cell["failures"]
                or cell["unexpected_errors"]
                or not cell["audit_exact"]
                or not cell["business_unchanged"]
            ):
                raise RuntimeError("Falló la corrección funcional bajo carga")
        volume["destinations_cleaned"] = False
    finally:
        if process:
            state_file = target / "supervisor.json"
            if state_file.exists():
                state = json.loads(state_file.read_text())
                (target / ("stop_" + state["instance"] + ".request")).touch()
            try:
                process.wait(45)
            except subprocess.TimeoutExpired:
                parent = psutil.Process(process.pid)
                for child in parent.children(recursive=True):
                    args = child.cmdline()
                    if "scripts.supervisor" in args and str(target) in args:
                        child.kill()
                process.wait(10)
        if log:
            log.close()
        sandbox.close()
        destination["cleaned"] = True
        if "volume" in locals():
            volume["destinations_cleaned"] = True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--volumes", nargs="+", type=int, choices=[60, 3000], default=[60, 3000])
    parser.add_argument("--users", nargs="+", type=int, choices=[1, 5, 10], default=[1, 5, 10])
    parser.add_argument("--duration", type=int, default=300)
    args = parser.parse_args()
    if len(args.users) != len(set(args.users)) or len(args.volumes) != len(set(args.volumes)):
        raise ValueError("No se repiten escenarios en la misma matriz")
    if os.environ.get("BD2_TEST_RUN_ID"):
        raise RuntimeError("No se inicia la carga desde otro destino temporal")
    if not args.smoke and args.duration < 300:
        raise ValueError("La certificación exige al menos 300 segundos por escenario")
    if not 10 <= args.duration <= 600:
        raise ValueError("Duración fuera de rango")
    folder = (
        ROOT
        / "evidencias/correcciones_rendimiento"
        / ("smoke_" if args.smoke else "carga_")
        / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6])
    )
    folder.mkdir(parents=True)
    report = {
        "schema_version": 2,
        "state": "EN_PROCESO",
        "certification": not args.smoke,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "protocol": "RENDIMIENTO_PROTOCOLO.md",
        "targets": TARGETS,
        "transport": "HTTP TCP real; servidor separado; bucle cerrado con pausa 150 ms",
        "volumes": [],
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "cpu_physical": psutil.cpu_count(logical=False),
            "cpu_logical": psutil.cpu_count(),
            "memory_gib": round(psutil.virtual_memory().total / 1073741824, 2),
        },
    }
    paths = [
        "RENDIMIENTO_PROTOCOLO.md",
        "tests_support/runner.py",
        "tests_support/load_data.py",
        "tests_support/load_driver.py",
        "tests_support/load_http.py",
        "tests_support/load_resources.py",
        "tests_support/load_server.py",
        "web_api/server.py",
        "web_api/routes.py",
        "web_api/identity.py",
        "web_api/export_worker.py",
        "web_api/report_table.py",
        "web_api/report_export.py",
        "web_api/services.py",
        "app/service.py",
        "app/passwords.py",
    ]
    report["source_manifest"] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in paths
    }
    report["git_base"] = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
    ).strip()
    report["environment"]["packages"] = {
        name: importlib.metadata.version(name)
        for name in ["fastapi", "oracledb", "pymongo", "reportlab", "httpx", "psutil", "pypdf"]
    }
    report["environment"]["pdf_workers"] = 2
    admin_config = {
        "user": "SYS",
        "password": os.environ["BD2_ORACLE_ADMIN_PASSWORD"],
        "dsn": os.environ["ORACLE_DSN"],
        "mode": oracledb.AUTH_MODE_SYSDBA,
        "tcp_connect_timeout": 5,
    }
    with (
        oracledb.connect(**admin_config) as admin,
        MongoClient(
            "127.0.0.1",
            27018,
            username="bd2_admin",
            password=os.environ["BD2_MONGO_ADMIN_PASSWORD"],
            authSource="admin",
            serverSelectionTimeoutMS=5000,
            tz_aware=True,
        ) as client,
    ):
        admin.call_timeout = 300000
        before = source_snapshot(admin, client)
        write(folder / "origen_antes.json", before)
        report["environment"]["mongo_version"] = client.server_info()["version"]
        limits = json.loads(
            subprocess.check_output(
                [
                    os.environ["TELECOM_DOCKER_EXE"],
                    "inspect",
                    os.environ.get("TELECOM_ORACLE_CONTAINER", "bd2-oracle"),
                    "--format",
                    "{{json .HostConfig}}",
                ],
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        )
        report["environment"]["oracle_container"] = {
            "memory_gib": limits["Memory"] / 1073741824,
            "cpus": limits["NanoCpus"] / 1e9,
        }
        with admin.cursor() as cur:
            cur.execute("SELECT banner_full FROM v$version")
            report["environment"]["oracle_version"] = cur.fetchone()[0]
        try:
            for records in args.volumes:
                run_volume(
                    admin,
                    client,
                    admin_config,
                    records,
                    args.users,
                    args.duration,
                    3 if args.smoke else 20,
                    folder,
                    report,
                )
            report["state"] = "SMOKE_VERIFICADO" if args.smoke else "VERIFICADO"
        except Exception as exc:
            report.update(
                state="INTERRUMPIDO" if (folder / "cancel.request").exists() else "FALLIDO",
                error_type=type(exc).__name__,
            )
            raise
        finally:
            after = source_snapshot(admin, client)
            write(folder / "origen_despues.json", after)
            report["source_unchanged"] = before == after
            if before != after:
                report["state"] = "FALLIDO_ORIGEN_CAMBIO"
            cells = [cell for volume in report["volumes"] for cell in volume["cells"]]
            report["targets_passed"] = bool(cells) and all(cell["passed"] for cell in cells)
            report["matrix_complete"] = (
                len(cells) == 6
                and {(cell["records_per_entity"], cell["users"]) for cell in cells}
                == {(r, u) for r in (60, 3000) for u in (1, 5, 10)}
                and all(
                    cell["admission_seconds"] >= 300 and cell["warmup_seconds"] >= 20
                    for cell in cells
                )
            )
            report["finished_at"] = datetime.now(timezone.utc).isoformat()
            write(folder / "resultado.json", report)
            if (
                report["state"] == "VERIFICADO"
                and report["matrix_complete"]
                and report["source_unchanged"]
                and all(volume.get("destinations_cleaned") for volume in report["volumes"])
            ):
                report["evidence_folder"] = str(folder.relative_to(ROOT))
                pending = folder.parent.parent / "resultado.pending.json"
                write(pending, report)
                pending.replace(folder.parent.parent / "resultado.json")
            print(
                json.dumps(
                    {
                        "state": report["state"],
                        "source_unchanged": report["source_unchanged"],
                        "targets_passed": report["targets_passed"],
                        "folder": str(folder),
                    }
                ),
                flush=True,
            )
    return 0 if report["state"] in ("VERIFICADO", "SMOKE_VERIFICADO") else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(
            "Carga interrumpida: "
            + type(exc).__name__
            + ". Consultar resultado y logs de esta ejecución.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
