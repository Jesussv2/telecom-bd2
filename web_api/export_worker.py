"""Procesos acotados para que el PDF no retenga la ejecución Python de la API."""

import os
import threading
from concurrent.futures import ProcessPoolExecutor
from web_api.report_export import pdf_bytes


def initialize():
    for name in list(os.environ):
        if name.startswith("WEB_") or "PASSWORD" in name or name in ("MONGO_USER", "ORACLE_USER"):
            os.environ.pop(name, None)


class PdfExporter:
    def __init__(self, workers=2):
        self.pool = (
            ProcessPoolExecutor(max_workers=workers, initializer=initialize) if workers else None
        )
        self.slots = threading.BoundedSemaphore(16)

    def build(self, report):
        if self.pool is None:
            return pdf_bytes(report)
        with self.slots:
            return self.pool.submit(pdf_bytes, report).result(timeout=120)

    def close(self):
        if self.pool:
            self.pool.shutdown(wait=True, cancel_futures=True)
