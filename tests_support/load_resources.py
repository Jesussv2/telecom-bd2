"""Muestreo de recursos y bloqueos, separado del generador HTTP."""

import json
import os
import subprocess
import threading
import time
import oracledb
import psutil
from tests_support.load_http import percentile


class Sampler:
    def __init__(self, server, admin_config, names, output):
        self.server = server
        self.admin_config = admin_config
        self.names = names
        self.output = output
        self.stop = threading.Event()
        self.thread = None
        self.samples = []
        self.errors = []

    def start(self):
        self.thread = threading.Thread(target=self.loop)
        self.thread.start()

    def loop(self):
        processes = {}
        try:
            for proc in psutil.Process(self.server).children(recursive=True):
                processes[proc.pid] = proc
        except psutil.Error:
            pass
        for proc in psutil.process_iter(["name"]):
            if proc.info["name"] == "mongod.exe":
                try:
                    if (
                        os.environ["TELECOM_RUNTIME_ROOT"].lower()
                        in " ".join(proc.cmdline()).lower()
                    ):
                        processes[proc.pid] = proc
                except psutil.Error:
                    pass
        generator = psutil.Process()
        processes[generator.pid] = generator
        for proc in processes.values():
            proc.cpu_percent()
        psutil.cpu_percent()
        conn = None
        last_docker = 0
        try:
            conn = oracledb.connect(**self.admin_config)
            conn.call_timeout = 3000
            with self.output.open("w", encoding="utf-8") as file:
                while not self.stop.is_set():
                    row = {
                        "at": time.time(),
                        "host_cpu_percent": psutil.cpu_percent(),
                        "host_memory_percent": psutil.virtual_memory().percent,
                        "processes": [],
                    }
                    for pid, proc in processes.items():
                        try:
                            role = (
                                "generator"
                                if pid == generator.pid
                                else "mongo"
                                if proc.name() == "mongod.exe"
                                else "server"
                            )
                            row["processes"].append(
                                {
                                    "role": role,
                                    "cpu_percent_one_core": proc.cpu_percent(),
                                    "rss_mib": round(proc.memory_info().rss / 1048576, 2),
                                }
                            )
                        except psutil.Error:
                            pass
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT COUNT(*) FROM v$session WHERE username IN (:a,:b,:c) AND blocking_session IS NOT NULL",
                            a=self.names["A"],
                            b=self.names["O"],
                            c=self.names["R"],
                        )
                        row["oracle_blocked_sessions"] = cur.fetchone()[0]
                        cur.execute(
                            "SELECT event,COUNT(*) FROM v$session WHERE username IN (:a,:b,:c) AND state='WAITING' AND wait_class<>'Idle' GROUP BY event",
                            a=self.names["A"],
                            b=self.names["O"],
                            c=self.names["R"],
                        )
                        row["oracle_waits"] = [{"event": event, "sessions": n} for event, n in cur]
                    if time.monotonic() - last_docker >= 10:
                        try:
                            value = subprocess.check_output(
                                [
                                    os.environ["TELECOM_DOCKER_EXE"],
                                    "stats",
                                    os.environ.get("TELECOM_ORACLE_CONTAINER", "bd2-oracle"),
                                    "--no-stream",
                                    "--format",
                                    "{{json .}}",
                                ],
                                timeout=8,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                text=True,
                            )
                            stats = json.loads(value)
                            row["oracle_container"] = {
                                k: stats[k] for k in ["CPUPerc", "MemUsage", "MemPerc", "PIDs"]
                            }
                            last_docker = time.monotonic()
                        except Exception as exc:
                            self.errors.append(type(exc).__name__)
                    file.write(json.dumps(row) + "\n")
                    file.flush()
                    self.samples.append(row)
                    self.stop.wait(2)
        except Exception as exc:
            self.errors.append(type(exc).__name__)
        finally:
            if conn:
                conn.close()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(15)

    def summary(self):
        def stats(values):
            return {"p95": percentile(values, 0.95), "max": max(values, default=None)}

        result = {
            "samples": len(self.samples),
            "sampling_errors": self.errors,
            "host_cpu_percent": stats([r["host_cpu_percent"] for r in self.samples]),
            "host_memory_percent": stats([r["host_memory_percent"] for r in self.samples]),
            "oracle_blocked_sessions_max": max(
                (r["oracle_blocked_sessions"] for r in self.samples), default=None
            ),
            "roles": {},
        }
        for role in ["generator", "server", "mongo"]:
            result["roles"][role] = {
                key: stats(
                    [
                        sum(p[key] for p in row["processes"] if p["role"] == role)
                        for row in self.samples
                    ]
                )
                for key in ["cpu_percent_one_core", "rss_mib"]
            }
        container = [row["oracle_container"] for row in self.samples if "oracle_container" in row]
        result["oracle_container"] = {
            "cpu_percent_max": max(
                (float(row["CPUPerc"].strip("%")) for row in container), default=None
            ),
            "memory_percent_max": max(
                (float(row["MemPerc"].strip("%")) for row in container), default=None
            ),
            "last_memory_usage": container[-1]["MemUsage"] if container else None,
        }
        return result
