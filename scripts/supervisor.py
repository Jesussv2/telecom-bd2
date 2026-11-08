"""Supervisa exclusivamente el servidor hijo creado por esta instancia."""

import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ChildJob:
    """El cierre libera exclusivamente el árbol creado por este supervisor en Windows."""

    def __init__(self):
        self.handle = None
        if os.name == "nt":
            self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            self.kernel.CreateJobObjectW.restype = ctypes.c_void_p
            self.kernel.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.kernel.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            self.kernel.SetInformationJobObject.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_uint32,
            ]
            self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
            self.handle = self.kernel.CreateJobObjectW(None, None)
            if not self.handle:
                raise OSError("No se creó el grupo del servidor.")

            class BasicLimits(ctypes.Structure):
                _fields_ = [
                    ("process_time", ctypes.c_int64),
                    ("job_time", ctypes.c_int64),
                    ("flags", ctypes.c_uint32),
                    ("minimum", ctypes.c_size_t),
                    ("maximum", ctypes.c_size_t),
                    ("active", ctypes.c_uint32),
                    ("affinity", ctypes.c_size_t),
                    ("priority", ctypes.c_uint32),
                    ("scheduling", ctypes.c_uint32),
                ]

            class ExtendedLimits(ctypes.Structure):
                _fields_ = [
                    ("basic", BasicLimits),
                    ("io", ctypes.c_uint64 * 6),
                    ("memory", ctypes.c_size_t * 4),
                ]

            limits = ExtendedLimits()
            limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not self.kernel.SetInformationJobObject(
                self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)
            ):
                self.close()
                raise OSError("No se configuró la limpieza del grupo del servidor.")

    def assign(self, child):
        if self.handle and not self.kernel.AssignProcessToJobObject(
            self.handle, int(child._handle)
        ):
            child.terminate()
            child.wait(10)
            raise OSError("No se registró el proceso hijo en su grupo privado.")

    def close(self):
        if self.handle:
            self.kernel.TerminateJobObject(self.handle, 72)
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def write_state(path, data):
    pending = path.with_suffix(".pending.json")
    pending.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    pending.replace(path)


def supervise(command, folder, port, max_restarts=5, window=300, backoff=1):
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / "supervisor.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    instance = uuid.uuid4().hex
    os.write(descriptor, instance.encode())
    os.close(descriptor)
    request = folder / ("stop_" + instance + ".request")
    state_path = folder / "supervisor.json"
    state = {
        "instance": instance,
        "supervisor_pid": os.getpid(),
        "project_root": str(ROOT),
        "port": port,
        "status": "starting",
        "restarts": 0,
        "child_pid": None,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    restarts = deque()
    child = None
    job = None
    try:
        job = ChildJob()
        while not request.exists():
            env = dict(
                os.environ,
                TELECOM_WEB_PORT=str(port),
                PYTHONIOENCODING="utf-8",
                TELECOM_STOP_REQUEST=str(request),
            )
            for name in list(env):
                if name.startswith("BD2_") and "PASSWORD" in name:
                    env.pop(name, None)
            for name in ["ORACLE_USER", "ORACLE_PASSWORD", "MONGO_PASSWORD", "MONGO_USER"]:
                env.pop(name, None)
            for filename in ["server.stdout.log", "server.stderr.log"]:
                log = folder / filename
                if log.exists() and log.stat().st_size > 2 * 1024 * 1024:
                    for index in range(4, 0, -1):
                        old = folder / (filename + "." + str(index))
                        new = folder / (filename + "." + str(index + 1))
                        if old.exists():
                            old.replace(new)
                    log.replace(folder / (filename + ".1"))
            with (
                (folder / "server.stdout.log").open("a", encoding="utf-8") as stdout,
                (folder / "server.stderr.log").open("a", encoding="utf-8") as stderr,
            ):
                child = subprocess.Popen(
                    command,
                    cwd=ROOT,
                    env=env,
                    stdout=stdout,
                    stderr=stderr,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                job.assign(child)
                state.update(status="running", child_pid=child.pid)
                write_state(state_path, state)
                while child.poll() is None and not request.exists():
                    time.sleep(0.2)
                if request.exists():
                    break
                now = time.monotonic()
                while restarts and restarts[0] < now - window:
                    restarts.popleft()
                if len(restarts) >= max_restarts:
                    state.update(status="failed", exit_code=child.returncode)
                    write_state(state_path, state)
                    return 3
                restarts.append(now)
                state["restarts"] += 1
                state.update(status="restarting", last_exit_code=child.returncode)
                write_state(state_path, state)
                until = time.monotonic() + min(30, backoff * 2 ** (len(restarts) - 1))
                while time.monotonic() < until and not request.exists():
                    time.sleep(0.1)
        state["status"] = "stopped"
        return 0
    finally:
        if child and child.poll() is None:
            request.touch()
            try:
                child.wait(30)
            except subprocess.TimeoutExpired:
                if job:
                    job.close()
                child.terminate()
                child.wait(5)
        if job:
            job.close()
        state["child_pid"] = None
        write_state(state_path, state)
        request.unlink(missing_ok=True)
        if lock.exists() and lock.read_text(encoding="ascii") == instance:
            lock.unlink()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", required=True)
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise ValueError("Puerto inválido.")
    command = [
        sys.executable,
        "-m",
        "scripts.web_process",
        "--port",
        str(args.port),
    ]
    return supervise(command, args.folder, args.port)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FileExistsError:
        print(
            "Ya existe un supervisor registrado. Revisa Estado-Web.cmd; no se inició otro servidor.",
            file=sys.stderr,
        )
        raise SystemExit(2) from None
