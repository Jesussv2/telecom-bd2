"""Ensayo y capturas actuales en bases efímeras; compara todo el origen al terminar."""

import json
import os
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

import httpx
from scripts import respaldos as native
from scripts.fingerprints import source_snapshot
from scripts.recovery_capture import source_digest
from tests_support.runner import Sandbox, child_environment


def main():
    root = native.ROOT
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 5173)) == 0:
            raise RuntimeError("El puerto de ensayo está ocupado.")
    folder = (
        root
        / "evidencias/entrega_final"
        / (
            "ensayo_"
            + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            + "_"
            + uuid.uuid4().hex[:6]
        )
    )
    folder.mkdir()
    result = {
        "status": "EN_PROCESO",
        "scope": "ENSAYO_AUTOMATIZADO_AISLADO",
        "academic_attendance_proved": False,
        "team_rehearsal_proved": False,
    }
    with native.oracle(admin=True) as admin, native.mongo() as client:
        before = source_snapshot(admin, client)
        sandbox = Sandbox(admin, client, 2)
        try:
            sandbox.create()
            accounts = json.loads(os.environ["WEB_LOGIN_CONFIG"])
            accounts["operador"].update(admin=True, display="Operador de ensayo")
            env = dict(
                child_environment(),
                WEB_LOGIN_CONFIG=json.dumps(accounts),
                TELECOM_WEB_PORT="5173",
                TELECOM_LOG_DIR=str(folder / "logs"),
                BD2_TEST_BASE_URL="http://127.0.0.1:5173",
                BD2_TEST_EVIDENCE=str(folder),
            )
            node = os.environ.get("TELECOM_ARTIFACT_NODE", "node")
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
                    cwd=root,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                try:
                    with httpx.Client(trust_env=False, timeout=1) as http:
                        for _ in range(150):
                            try:
                                if http.get("http://127.0.0.1:5173/api/ready").status_code == 200:
                                    break
                            except httpx.HTTPError:
                                pass
                            time.sleep(0.2)
                        else:
                            raise RuntimeError("No respondió la copia de ensayo.")
                    for script in (
                        "tests_web/browser_isolated.cjs",
                        "scripts/entrega/ensayo_navegador.cjs",
                    ):
                        code = subprocess.call([node, script], cwd=root, env=env)
                        if code:
                            raise RuntimeError("Falló el ensayo de navegador.")
                    result["status"] = "VERIFICADO"
                finally:
                    state_file = folder / "supervisor.json"
                    if state_file.exists():
                        state = json.loads(state_file.read_text())
                        (folder / ("stop_" + state["instance"] + ".request")).touch()
                        server.wait(45)
                    elif server.poll() is None:
                        server.terminate()
                        server.wait(10)
        except Exception:
            result["status"] = "FALLIDO"
            raise
        finally:
            sandbox.close()
            result.update(
                temporary_destinations_removed=True,
                source_unchanged=before == source_snapshot(admin, client),
                source_fingerprint=source_digest(before),
            )
            if not result["source_unchanged"]:
                result["status"] = "FALLIDO"
            native.write_json(folder / "resultado.json", result)
    if result["status"] != "VERIFICADO":
        raise RuntimeError("No se certificó el ensayo.")
    model_path = root / "scripts/entrega/datos_modelo.json"
    model = json.loads(model_path.read_text(encoding="utf-8"))
    model["rehearsal_evidence"] = str(folder.relative_to(root))
    native.write_json(model_path, model)
    print(json.dumps({**result, "evidence": str(folder.relative_to(root))}))


if __name__ == "__main__":
    main()
