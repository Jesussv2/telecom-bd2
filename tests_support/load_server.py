"""Instrumentación aislada: conserva autorización y transacciones de la aplicación."""

import math
import json
import os
import threading
import time
from fastapi import Request, HTTPException
from tests_support.safety import require_isolated
from web_api.server import create_app as application


class MeasuredLock:
    def __init__(self, lock):
        self.lock = lock
        self.guard = threading.Lock()
        self.local = threading.local()
        self.waits = []
        self.holds = []

    def __enter__(self):
        start = time.perf_counter()
        self.lock.acquire()
        acquired = time.perf_counter()
        self.local.start = acquired
        with self.guard:
            self.waits.append((acquired - start) * 1000)
        return self

    def __exit__(self, *args):
        elapsed = (time.perf_counter() - self.local.start) * 1000
        self.lock.release()
        with self.guard:
            self.holds.append(elapsed)

    def snapshot(self):
        with self.guard:

            def stats(values):
                ordered = sorted(values)
                return {
                    "n": len(ordered),
                    "total_ms": round(sum(ordered), 2),
                    "p95_ms": round(ordered[max(0, math.ceil(len(ordered) * 0.95) - 1)], 2)
                    if ordered
                    else 0,
                    "max_ms": round(max(ordered, default=0), 2),
                }

            return {"wait": stats(self.waits), "hold": stats(self.holds)}


class MeasuredPool:
    def __init__(self, pool):
        self.pool = pool
        self.guard = threading.Lock()
        self.waits = []

    def acquire(self):
        start = time.perf_counter()
        connection = self.pool.acquire()
        with self.guard:
            self.waits.append((time.perf_counter() - start) * 1000)
        return connection

    def close(self, *args, **kwargs):
        return self.pool.close(*args, **kwargs)

    def snapshot(self):
        with self.guard:
            values = sorted(self.waits)
            return {
                "n": len(values),
                "p95_ms": round(values[max(0, math.ceil(len(values) * 0.95) - 1)], 2)
                if values
                else 0,
                "max_ms": round(max(values, default=0), 2),
            }


def create_app():
    # El supervisor retira credenciales genéricas; la validación usa la cuenta web aislada.
    os.environ["ORACLE_USER"] = json.loads(os.environ["WEB_DB_CONFIG"])["operator"]["oracle_user"]
    require_isolated()
    app = application()
    store = app.state.identity
    store.lock = MeasuredLock(store.lock)
    store.pool = MeasuredPool(store.pool)

    @app.get("/api/benchmark-metrics")
    def metrics(request: Request):
        user = store.session(request.cookies.get("telecom_session", ""))
        if not user["admin"]:
            raise HTTPException(403, "Requiere administración de la prueba.")
        return {
            **store.lock.snapshot(),
            "connection_acquire": store.pool.snapshot(),
            "scope": "desde el arranque del servidor de este volumen",
        }

    return app
