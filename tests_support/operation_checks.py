"""Fallos reales de conexiones efímeras; nunca apaga los motores originales."""

import ctypes
import http.cookiejar
import json
import select
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from unittest.mock import patch

from tests_support.safety import require_isolated

ROOT = Path(__file__).resolve().parents[1]


class Forwarder:
    def __init__(self, target):
        self.target = target
        self.enabled = True
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.connections = set()
        self.socket = socket.socket()
        self.socket.bind(("127.0.0.1", 0))
        self.port = self.socket.getsockname()[1]
        self.socket.listen()
        self.socket.settimeout(0.2)
        self.threads = []
        self.thread = threading.Thread(target=self.accept)
        self.thread.start()

    def accept(self):
        while not self.stop.is_set():
            try:
                client, _ = self.socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            thread = threading.Thread(target=self.forward, args=(client,))
            self.threads.append(thread)
            thread.start()

    def forward(self, client):
        remote = None
        try:
            with self.lock:
                if not self.enabled:
                    return
                remote = socket.create_connection(("127.0.0.1", self.target), 2)
                self.connections.update((client, remote))
            while self.enabled and not self.stop.is_set():
                readable, _, _ = select.select([client, remote], [], [], 0.2)
                for source in readable:
                    data = source.recv(65536)
                    if not data:
                        return
                    (remote if source is client else client).sendall(data)
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                for connection in (client, remote):
                    if connection:
                        self.connections.discard(connection)
                        connection.close()

    def toggle(self, enabled):
        with self.lock:
            self.enabled = enabled
            if not enabled:
                for connection in list(self.connections):
                    try:
                        connection.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

    def close(self):
        self.stop.set()
        self.toggle(False)
        self.socket.close()
        self.thread.join(5)
        for thread in self.threads:
            thread.join(5)


def wait_for(action, timeout=65):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            value = action()
            if value:
                return value
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.3)
    raise RuntimeError("No se alcanzó el estado esperado en la prueba de operación.")


def process_info(pid):
    command = f'Get-CimInstance Win32_Process -Filter "ProcessId={int(pid)}" | Select-Object ProcessId,ParentProcessId,Name,CommandLine | ConvertTo-Json -Compress'
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=True,
    )
    return json.loads(result.stdout) if result.stdout.strip() else None


def kill_owned_server(state, port):
    pid = int(state["child_pid"])
    info = process_info(pid)
    if not info or info["ParentProcessId"] != state["supervisor_pid"]:
        raise RuntimeError("El proceso hijo no pertenece al supervisor de prueba.")
    # En Windows el lanzador del entorno virtual tiene un segundo python hijo.
    command = f'Get-CimInstance Win32_Process -Filter "ParentProcessId={pid}" | Select-Object ProcessId,ParentProcessId,Name,CommandLine | ConvertTo-Json -Compress'
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    children = json.loads(result.stdout) if result.stdout.strip() else []
    if isinstance(children, dict):
        children = [children]
    children = [
        item
        for item in children
        if item["Name"].lower() == "python.exe"
        and "-m scripts.web_process" in (item["CommandLine"] or "")
    ]
    if children:
        if len(children) != 1:
            raise RuntimeError("Árbol de procesos inesperado; no se interrumpe.")
        info = children[0]
    if (
        info["Name"].lower() != "python.exe"
        or "-m scripts.web_process" not in info["CommandLine"]
        or f"--port {port}" not in info["CommandLine"]
    ):
        raise RuntimeError("No se interrumpe un proceso ajeno al servidor aislado.")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(1, False, int(info["ProcessId"]))
    if not handle:
        raise OSError("No se abrió el servidor aislado.")
    try:
        if not kernel.TerminateProcess(handle, 71):
            raise OSError("No se interrumpió el servidor aislado.")
    finally:
        kernel.CloseHandle(handle)


def run_recovery(folder, environment):
    require_isolated()
    folder = Path(folder) / "operacion"
    folder.mkdir()
    oracle, mongo = Forwarder(1521), Forwarder(27018)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = dict(
        environment,
        TELECOM_WEB_PORT=str(port),
        TELECOM_LOG_DIR=str(folder / "logs"),
        WEB_INTEGRITY_INTERVAL="0",
    )
    configs = json.loads(env["WEB_DB_CONFIG"])
    for config in configs.values():
        config.update(
            oracle_dsn=f"127.0.0.1:{oracle.port}/FREEPDB1",
            mongo_port=mongo.port,
            mongo_direct_connection=True,
        )
    auth = json.loads(env["WEB_AUTH_CONFIG"])
    auth["dsn"] = f"127.0.0.1:{oracle.port}/FREEPDB1"
    env.update(WEB_DB_CONFIG=json.dumps(configs), WEB_AUTH_CONFIG=json.dumps(auth))
    cookies = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
    base = f"http://127.0.0.1:{port}"

    def request(path, body=None):
        headers = {"Origin": base, "Content-Type": "application/json"}
        req = urllib.request.Request(
            base + "/api" + path, data=json.dumps(body).encode() if body else None, headers=headers
        )
        try:
            response = opener.open(req, timeout=3)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, json.load(response)

    def status_ready():
        status, value = request("/ready")
        return value if status == 200 else None

    log = (folder / "supervisor_test.log").open("w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "-m", "scripts.supervisor", "--folder", str(folder), "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    state_path = folder / "supervisor.json"
    report = {"original_engines_stopped": False}
    try:
        wait_for(status_ready)
        before_instance = request("/health")[1]["instance"]
        accounts = json.loads(env["WEB_LOGIN_CONFIG"])
        code, _ = request(
            "/auth/login", {"username": "consulta", "password": accounts["consulta"]["password"]}
        )
        if code != 200:
            raise RuntimeError("No se inició la sesión de prueba.")
        state = json.loads(state_path.read_text())
        kill_owned_server(state, port)

        def restarted():
            value = status_ready()
            if not value:
                return None
            health_code, health = request("/health")
            return value if health_code == 200 and health["instance"] != before_instance else None

        wait_for(restarted)
        report["session_survives_server_restart"] = request("/auth/me")[0] == 200
        report["automatic_restart"] = json.loads(state_path.read_text())["restarts"] == 1
        for name, forwarder in [("mongo", mongo), ("oracle", oracle)]:
            forwarder.toggle(False)

            def degraded():
                code, value = request("/ready")
                deps = value["dependencies"]
                return value if code == 503 and not deps[name + "_reader"]["ok"] else None

            wait_for(degraded)
            report[name + "_failure_detected"] = request("/health")[0] == 200
            forwarder.toggle(True)
            wait_for(status_ready)
            report[name + "_recovered"] = request("/auth/me")[0] == 200
        if not all(value for key, value in report.items() if key != "original_engines_stopped"):
            raise RuntimeError("La recuperación o persistencia no pasó la prueba.")
        return report
    finally:
        oracle.toggle(True)
        mongo.toggle(True)
        if state_path.exists():
            state = json.loads(state_path.read_text())
            (folder / ("stop_" + state["instance"] + ".request")).touch()
        try:
            process.wait(40)
        finally:
            log.close()
            oracle.close()
            mongo.close()


def run_retention(admin, schema):
    require_isolated()
    from scripts.retencion_operacion import archive_and_prune, candidates

    now = time.time()
    event, run_id = str(uuid.uuid4()), str(uuid.uuid4())
    with admin.cursor() as cur:
        cur.execute(
            f"INSERT INTO {schema}.AUTH_EVENTS VALUES (:id,:occurred,:actor,:action,:target)",
            id=event,
            occurred=now - 91 * 86400,
            actor="prueba",
            action="retencion",
            target="sintetico",
        )
        cur.execute(
            f"INSERT INTO {schema}.AUTH_RUNS VALUES (:id,:occurred,:payload)",
            id=run_id,
            occurred=now - 31 * 86400,
            payload='{"status":"SYNTHETIC"}',
        )
    admin.commit()
    before = candidates(admin, schema, now)
    with patch("scripts.retencion_operacion.load_key", return_value=b"0" * 32):
        try:
            archive_and_prune(admin, schema, apply=True, now=now)
        except Exception as exc:
            if type(exc).__name__ != "InvalidTag":
                raise
        else:
            raise RuntimeError("Se permitió un archivo que no puede descifrarse.")
    if candidates(admin, schema, now) != before:
        raise RuntimeError("Se borraron filas pese a fallar la verificación privada.")
    result = archive_and_prune(admin, schema, apply=True, now=now)
    if any(candidates(admin, schema, now).values()):
        raise RuntimeError("No se eliminaron los candidatos archivados.")
    return {
        "status": result["status"],
        "counts": result["counts"],
        "roundtrip_verified": True,
        "tampered_key_blocks_deletion": True,
        "business_audit_touched": False,
    }
