"""Comprobación de la página de rendimiento en una copia temporal independiente."""

import json
import os
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
import httpx
import oracledb
from pymongo import MongoClient
from scripts.fingerprints import source_snapshot
from tests_support.runner import ROOT, Sandbox, child_environment, write_json


def main():
    if os.environ.get("BD2_TEST_RUN_ID"):
        raise RuntimeError("Se inicia desde el entorno original del lanzador.")
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 5173)) == 0:
            raise RuntimeError("El puerto de pruebas está ocupado; no se detuvo ningún proceso.")
    folder = (
        ROOT
        / "evidencias/correcciones_rendimiento"
        / (
            "ui_"
            + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            + "_"
            + uuid.uuid4().hex[:6]
        )
    )
    folder.mkdir()
    result = {"state": "EN_PROCESO", "scope": "PERFORMANCE_UI"}
    server = None
    with (
        oracledb.connect(
            user="SYS",
            password=os.environ["BD2_ORACLE_ADMIN_PASSWORD"],
            dsn=os.environ["ORACLE_DSN"],
            mode=oracledb.AUTH_MODE_SYSDBA,
        ) as admin,
        MongoClient(
            "127.0.0.1",
            27018,
            username="bd2_admin",
            password=os.environ["BD2_MONGO_ADMIN_PASSWORD"],
            authSource="admin",
            serverSelectionTimeoutMS=5000,
            tz_aware=True,
        ) as mongo,
    ):
        before = source_snapshot(admin, mongo)
        sandbox = Sandbox(admin, mongo, 2)
        try:
            sandbox.create()
            env = dict(
                child_environment(),
                TELECOM_WEB_PORT="5173",
                TELECOM_LOG_DIR=str(folder / "logs"),
                BD2_TEST_BASE_URL="http://127.0.0.1:5173",
                BD2_TEST_EVIDENCE=str(folder),
            )
            with (folder / "servidor.log").open("w", encoding="utf-8") as log:
                server = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "scripts.supervisor",
                        "--folder",
                        str(folder),
                        "--port",
                        "5173",
                    ],
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                try:
                    with httpx.Client(trust_env=False, timeout=0.5) as http:
                        for _ in range(100):
                            try:
                                if http.get("http://127.0.0.1:5173/api/ready").status_code == 200:
                                    break
                            except httpx.HTTPError:
                                pass
                            time.sleep(0.2)
                        else:
                            raise RuntimeError("No respondió la copia de interfaz.")
                    code = subprocess.call(
                        ["node", "tests_web/browser_performance.cjs"], cwd=ROOT, env=env
                    )
                    result["browser_exit"] = code
                    result["state"] = "VERIFICADO" if code == 0 else "FALLIDO"
                finally:
                    state = json.loads((folder / "supervisor.json").read_text())
                    (folder / ("stop_" + state["instance"] + ".request")).touch()
                    server.wait(45)
        finally:
            sandbox.close()
            result["temporary_destinations_cleaned"] = True
            result["source_unchanged"] = before == source_snapshot(admin, mongo)
            if not result["source_unchanged"]:
                result["state"] = "FALLIDO"
            write_json(folder / "resultado.json", result)
            print(json.dumps({**result, "folder": str(folder)}))
    return 0 if result["state"] == "VERIFICADO" else 1


if __name__ == "__main__":
    raise SystemExit(main())
