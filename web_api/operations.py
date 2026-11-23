"""Disponibilidad real y trabajos observables, sin exponer datos ni secretos."""

import copy
import json
import logging
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.database import BUSINESS_SCHEMA
from app.runtime import runtime_root
from web_api import integrity


def stamp():
    return datetime.now(timezone.utc).isoformat()


def error_code(exc):
    return {
        "type": type(exc).__name__,
        "code": getattr(exc, "code", None)
        or (getattr(exc.args[0], "code", None) if exc.args else None),
    }


def operation_logger(folder):
    logger = logging.Logger("telecom.operations", level=logging.INFO)
    if folder is False:
        logger.addHandler(logging.NullHandler())
    else:
        path = Path(folder or os.environ.get("TELECOM_LOG_DIR", runtime_root() / "logs"))
        path.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            path / "operations.jsonl", maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    return logger


class Operations:
    def __init__(self, services, store, interval=900, log_dir=None):
        if interval != 0 and not 60 <= interval <= 86400:
            raise ValueError("El intervalo debe ser cero o estar entre 60 y 86400 segundos.")
        self.services, self.store, self.interval = services, store, interval
        self.started = stamp()
        self.instance = str(uuid.uuid4())
        self.lock = threading.RLock()
        self.probe_lock = threading.Lock()
        self.stopping = threading.Event()
        self.executor = ThreadPoolExecutor(max_workers=5, thread_name_prefix="telecom-probe")
        self.logger = operation_logger(log_dir)
        self.thread = None
        self.integrity_thread = None
        self.checked = None
        self.readiness = {"status": "starting", "checked_at": None, "dependencies": {}}
        self.job = {
            "enabled": interval > 0,
            "interval_seconds": interval,
            "status": "pending",
            "last_attempt": None,
            "last_success": None,
            "last_failure": None,
            "error_id": None,
        }

    def event(self, action, **values):
        record = {"at": stamp(), "event": action, "instance": self.instance, **values}
        self.logger.info(json.dumps(record, ensure_ascii=False, separators=(",", ":")))

    def liveness(self):
        return {
            "application": "telecom-web",
            "status": "running",
            "version": "2.0.0",
            "instance": self.instance,
            "started_at": self.started,
        }

    @staticmethod
    def probe_oracle(service):
        with service.oracle() as conn, conn.cursor() as cur:
            conn.call_timeout = 1500
            cur.execute(f"SELECT id_cliente FROM {BUSINESS_SCHEMA}.CLIENTE WHERE ROWNUM<=1")
            cur.fetchall()

    @staticmethod
    def probe_mongo(service):
        service.db.logs_tecnicos.find_one({}, {"_id": 1}, max_time_ms=1500)
        hello = service.mongo.admin.command("hello", maxTimeMS=1500)
        if not (hello.get("setName") or hello.get("msg") == "isdbgrid") or not hello.get(
            "isWritablePrimary", True
        ):
            raise RuntimeError("transactions_unavailable")

    def check_now(self):
        if not self.probe_lock.acquire(blocking=False):
            return self.snapshot()
        try:
            probes = {"identity": self.store.check_health}
            for role in ("operator", "reader"):
                probes["oracle_" + role] = lambda role=role: self.probe_oracle(self.services[role])
                probes["mongo_" + role] = lambda role=role: self.probe_mongo(self.services[role])

            def check(probe):
                try:
                    probe()
                    return {"ok": True}
                except Exception as exc:
                    return {"ok": False, **error_code(exc)}

            tasks = {name: self.executor.submit(check, probe) for name, probe in probes.items()}
            dependencies = {name: future.result() for name, future in tasks.items()}
            status = (
                "ready" if all(result["ok"] for result in dependencies.values()) else "degraded"
            )
            with self.lock:
                previous = self.readiness["status"]
                self.readiness = {
                    "status": status,
                    "checked_at": stamp(),
                    "dependencies": dependencies,
                }
                self.checked = time.monotonic()
            if status != previous:
                self.event(
                    "availability_changed",
                    status=status,
                    dependencies=dependencies,
                    error_id=str(uuid.uuid4()) if status != "ready" else None,
                )
            return self.snapshot()
        finally:
            self.probe_lock.release()

    def snapshot(self):
        with self.lock:
            result = {
                **self.liveness(),
                **copy.deepcopy(self.readiness),
                "integrity": copy.deepcopy(self.job),
            }
            if self.checked is not None and time.monotonic() - self.checked > 45:
                result["status"] = "degraded"
                result["monitor_stale"] = True
            return result

    def public_snapshot(self):
        full = self.snapshot()
        result = {
            "application": full["application"],
            "status": full["status"],
            "dependencies": {
                name: {"ok": bool(value.get("ok"))} for name, value in full["dependencies"].items()
            },
            "integrity": {"status": full["integrity"]["status"]},
        }
        if full.get("monitor_stale"):
            result["monitor_stale"] = True
        return result

    def run_integrity(self, actor="programador"):
        with self.lock:
            self.job.update(status="running", last_attempt=stamp())
        result = None
        try:
            result = integrity.run(self.services["reader"], self.store, actor, cancel=self.stopping)
            if result["status"] == "ERROR":
                raise RuntimeError("integrity_read_failed")
            with self.lock:
                self.job.update(status=result["status"], error_id=None)
                if result["status"] != "CANCELLED":
                    self.job["last_success"] = stamp()
            self.event("integrity_completed", run_id=result["id"], status=result["status"])
            return result
        except Exception as exc:
            correlation = (
                result["id"] if result and result.get("status") == "ERROR" else str(uuid.uuid4())
            )
            with self.lock:
                self.job.update(status="ERROR", last_failure=stamp(), error_id=correlation)
            self.event("integrity_failed", error_id=correlation, **error_code(exc))
            raise

    def start(self):
        try:
            previous = self.store.runs()
            with self.lock:
                self.job["last_success"] = next(
                    (r["started"] for r in previous if r.get("status") in ("CLEAN", "ISSUES")), None
                )
                self.job["last_failure"] = next(
                    (r["started"] for r in previous if r.get("status") == "ERROR"), None
                )
                if previous:
                    latest = previous[0]
                    self.job.update(status=latest["status"], last_attempt=latest["started"])
                    if latest["status"] == "ERROR":
                        self.job["error_id"] = latest["id"]
        except Exception as exc:
            self.event(
                "integrity_history_unavailable", error_id=str(uuid.uuid4()), **error_code(exc)
            )
        self.thread = threading.Thread(target=self.loop, name="telecom-maintenance", daemon=True)
        self.thread.start()
        if self.interval:
            self.integrity_thread = threading.Thread(
                target=self.integrity_loop, name="telecom-integrity", daemon=True
            )
            self.integrity_thread.start()

    def integrity_loop(self):
        delay = 30
        while not self.stopping.wait(delay):
            try:
                self.run_integrity()
            except Exception:
                # run_integrity ya registra el fallo y su identificador.
                pass
            delay = self.interval

    def loop(self):
        next_cleanup = time.monotonic() + 60
        while not self.stopping.is_set():
            try:
                self.check_now()
            except Exception as exc:
                self.event("monitor_failed", error_id=str(uuid.uuid4()), **error_code(exc))
            if time.monotonic() >= next_cleanup:
                try:
                    counts = self.store.prune_transient()
                    if any(counts.values()):
                        self.event("expired_transient_removed", counts=counts)
                except Exception as exc:
                    self.event(
                        "transient_cleanup_failed", error_id=str(uuid.uuid4()), **error_code(exc)
                    )
                next_cleanup = time.monotonic() + 60
            self.stopping.wait(10)

    def close(self):
        self.stopping.set()
        for thread in (self.thread, self.integrity_thread):
            if thread is None:
                continue
            thread.join(20)
            if thread.is_alive():
                self.event("shutdown_incomplete", error_id=str(uuid.uuid4()))
                raise RuntimeError("El trabajo periódico todavía no terminó.")
        self.executor.shutdown(wait=True, cancel_futures=True)
        for handler in self.logger.handlers:
            handler.close()
