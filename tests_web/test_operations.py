"""Disponibilidad, limpieza y recuperación sin intervenir en motores de demostración."""

import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from app.runtime import font_files
from scripts.supervisor import supervise
from web_api.identity import Store
from web_api.operations import Operations
from web_api.server import create_app

USERS = {
    "ana.prueba": {
        "display": "Ana Prueba",
        "role": "operator",
        "admin": True,
        "password": "ClavePersonalPrueba92!",
    }
}


class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(test_path=":memory:")
        self.services = {role: MagicMock() for role in ("operator", "reader")}
        self.ops = Operations(self.services, self.store, interval=0, log_dir=False)

    def tearDown(self):
        self.ops.close()
        self.store.close()

    def test_readiness_checks_both_roles_and_transaction_support(self):
        for service in self.services.values():
            service.mongo.admin.command.return_value = {
                "setName": "test",
                "isWritablePrimary": True,
            }
        result = self.ops.check_now()
        self.assertEqual(result["status"], "ready")
        self.assertEqual(len(result["dependencies"]), 5)
        self.services["reader"].mongo.admin.command.return_value = {"isWritablePrimary": True}
        result = self.ops.check_now()
        self.assertEqual(result["status"], "degraded")
        self.assertFalse(result["dependencies"]["mongo_reader"]["ok"])
        self.assertEqual(self.ops.liveness()["status"], "running")

    def test_cached_monitor_becomes_stale(self):
        self.ops.checked = time.monotonic() - 46
        self.assertTrue(self.ops.snapshot()["monitor_stale"])
        self.assertEqual(self.ops.snapshot()["status"], "degraded")

    def test_readiness_updates_during_scheduled_integrity_run(self):
        app = create_app({}, self.services, self.store)
        ops = app.state.operations
        ops.interval = 60
        started = threading.Event()
        finish = threading.Event()
        for service in self.services.values():
            service.mongo.admin.command.return_value = {"setName": "test", "isWritablePrimary": True}

        def scan(*args, **kwargs):
            started.set()
            finish.wait(10)
            return {"id": "test", "status": "CLEAN"}

        # Acorta los intervalos del reloj sin acelerar las consultas ni el trabajo bloqueado.
        wait = ops.stopping.wait
        def wait_for_status(client, expected):
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                response = client.get("/api/ready")
                if response.status_code == expected:
                    self.assertEqual(response.json()["integrity"]["status"], "running")
                    return
                time.sleep(0.02)
            self.fail(f"No se observó HTTP {expected} durante la revisión")

        with patch.object(ops.stopping, "wait", side_effect=lambda delay: wait(delay / 1000)), \
             patch("web_api.operations.integrity.run", side_effect=scan), TestClient(app) as client:
            try:
                ops.start()
                self.assertTrue(started.wait(4))
                wait_for_status(client, 200)
                self.services["reader"].mongo.admin.command.side_effect = RuntimeError()
                wait_for_status(client, 503)
                self.services["reader"].mongo.admin.command.side_effect = None
                wait_for_status(client, 200)
            finally:
                finish.set()
                ops.close()

    def test_probe_errors_do_not_expose_exception_text(self):
        self.store.check_health = MagicMock(side_effect=RuntimeError("PASSWORD_SENTINEL"))
        result = self.ops.check_now()
        self.assertNotIn("PASSWORD_SENTINEL", json.dumps(result))
        self.assertEqual(result["dependencies"]["identity"]["type"], "RuntimeError")

    def test_failed_job_preserves_last_success_and_has_correlation(self):
        with patch(
            "web_api.operations.integrity.run", return_value={"id": "run1", "status": "CLEAN"}
        ):
            self.ops.run_integrity()
        success = self.ops.snapshot()["integrity"]["last_success"]
        with patch(
            "web_api.operations.integrity.run", side_effect=RuntimeError("PASSWORD_SENTINEL")
        ):
            with self.assertRaises(RuntimeError):
                self.ops.run_integrity()
        state = self.ops.snapshot()["integrity"]
        self.assertEqual(state["last_success"], success)
        self.assertEqual(state["status"], "ERROR")
        self.assertIsNotNone(state["last_failure"])
        self.assertEqual(len(state["error_id"]), 36)

    def test_cancelled_job_is_not_success(self):
        with patch(
            "web_api.operations.integrity.run", return_value={"id": "run1", "status": "CANCELLED"}
        ):
            self.ops.run_integrity()
        self.assertIsNone(self.ops.snapshot()["integrity"]["last_success"])

    def test_zero_disables_scheduler_and_invalid_interval_rejected(self):
        self.assertFalse(self.ops.snapshot()["integrity"]["enabled"])
        with self.assertRaises(ValueError):
            Operations({}, self.store, interval=1, log_dir=False)

    def test_transient_cleanup_keeps_active_sessions_and_security_events(self):
        self.store.seed(USERS)
        active, _ = self.store.login("ana.prueba", USERS["ana.prueba"]["password"], "prueba")
        expired, _ = self.store.login("ana.prueba", USERS["ana.prueba"]["password"], "prueba")
        import hashlib

        now = time.time()
        with self.store.db(True) as run:
            run(
                "UPDATE auth_sessions SET seen=:seen WHERE token_hash=:token",
                seen=now - 1801,
                token=hashlib.sha256(expired.encode()).hexdigest(),
            )
            events = run("SELECT COUNT(*) FROM auth_events").fetchone()[0]
            run("INSERT INTO auth_jobs VALUES ('old','holder',:expires)", expires=now - 1)
        counts = self.store.prune_transient(now)
        self.assertEqual(counts["sessions"], 1)
        self.assertEqual(counts["jobs"], 1)
        self.assertEqual(self.store.session(active)["username"], "ana.prueba")
        with self.store.db() as run:
            self.assertEqual(run("SELECT COUNT(*) FROM auth_events").fetchone()[0], events)

    def test_reloads_job_history_after_restart(self):
        self.store.save_run({"id": "success", "status": "CLEAN", "started": "2026-11-01T00:00:00Z"})
        self.store.save_run({"id": "failure", "status": "ERROR", "started": "2026-11-02T00:00:00Z"})
        with patch.object(self.ops, "loop"):
            self.ops.start()
            self.ops.thread.join(2)
        job = self.ops.snapshot()["integrity"]
        self.assertEqual(job["last_success"], "2026-11-01T00:00:00Z")
        self.assertEqual(job["last_failure"], "2026-11-02T00:00:00Z")
        self.assertEqual(job["status"], "ERROR")
        self.assertEqual(job["error_id"], "failure")

    def test_public_readiness_and_private_operations(self):
        self.store.check_health = MagicMock(side_effect=RuntimeError("PASSWORD_SENTINEL"))
        app = create_app(USERS, self.services, self.store)
        app.state.operations.check_now()
        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                self.assertEqual(client.get("/api/health").status_code, 200)
                ready = client.get("/api/ready")
                status = client.get("/api/status")
                self.assertEqual(ready.status_code, 503)
                self.assertEqual(status.status_code, 200)
                for body in (ready.json(), status.json()):
                    self.assertNotIn("instance", body)
                    self.assertNotIn("started_at", body)
                    self.assertNotIn("checked_at", body)
                    self.assertNotIn("error_id", body["integrity"])
                    for dep in body["dependencies"].values():
                        self.assertEqual(set(dep), {"ok"})
                self.assertEqual(client.get("/api/operations").status_code, 401)
                login = client.post(
                    "/api/auth/login",
                    headers={"Origin": "http://127.0.0.1:8770"},
                    json={"username": "ana.prueba", "password": USERS["ana.prueba"]["password"]},
                )
                self.assertEqual(login.status_code, 200)
                ops = client.get("/api/operations")
                self.assertEqual(ops.status_code, 200)
                self.assertIn("instance", ops.json())
                self.assertEqual(ops.json()["dependencies"]["identity"]["type"], "RuntimeError")
        finally:
            app.state.operations.close()

    def test_http_failures_have_safe_correlated_logs(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app({}, {}, self.store)
            app.state.operations.close()
            # Middleware conserva su referencia; sustituir únicamente el registrador.
            from web_api.operations import operation_logger

            app.state.operations.logger = operation_logger(directory)

            @app.get("/test-failure")
            def broken():
                raise RuntimeError("PASSWORD_SENTINEL")

            try:
                with TestClient(app, raise_server_exceptions=False) as client:
                    response = client.get("/test-failure")
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.headers["x-request-id"], response.json()["request_id"])
                content = Path(directory, "operations.jsonl").read_text(encoding="utf-8")
                self.assertIn(response.json()["request_id"], content)
                self.assertNotIn("PASSWORD_SENTINEL", content + response.text)
            finally:
                app.state.operations.close()

    def test_pdf_font_fallback(self):
        with patch.dict("os.environ", {"TELECOM_FONT_DIR": "Z:/no-existing-fonts"}):
            regular, bold = font_files()
        self.assertTrue(regular.is_file() and bold.is_file())


class SupervisorTests(unittest.TestCase):
    def test_retention_rejects_origin_from_test_context(self):
        from scripts.retencion_operacion import target_schema

        with patch.dict("os.environ", {"BD2_TEST_RUN_ID": "a12345678901"}):
            with self.assertRaises(ValueError):
                target_schema("TELECOM_AUTH_OWNER")
            self.assertEqual(target_schema("BD2_T_A12345678901_I"), "BD2_T_A12345678901_I")
        with patch.dict("os.environ", {"BD2_TEST_RUN_ID": "invalid"}):
            with self.assertRaises(ValueError):
                target_schema("TELECOM_AUTH_OWNER")

    def test_restart_limit_and_lock_release(self):
        with tempfile.TemporaryDirectory() as directory:
            code = supervise(
                [sys.executable, "-c", "raise SystemExit(7)"],
                directory,
                19870,
                max_restarts=2,
                backoff=0.01,
            )
            state = json.loads(Path(directory, "supervisor.json").read_text())
            self.assertEqual(code, 3)
            self.assertEqual(state["restarts"], 2)
            self.assertEqual(state["status"], "failed")
            self.assertIsNone(state["child_pid"])
            self.assertFalse(Path(directory, "supervisor.lock").exists())

    def test_stop_request_only_stops_owned_child(self):
        with tempfile.TemporaryDirectory() as directory:
            result = []
            thread = threading.Thread(
                target=lambda: result.append(
                    supervise(
                        [
                            sys.executable,
                            "-c",
                            'import os,time,pathlib; p=pathlib.Path(os.environ["TELECOM_STOP_REQUEST"]); exec("while not p.exists(): time.sleep(.1)")',
                        ],
                        directory,
                        19870,
                    )
                )
            )
            thread.start()
            try:
                for _ in range(100):
                    if Path(directory, "supervisor.json").exists():
                        break
                    time.sleep(0.02)
                state = json.loads(Path(directory, "supervisor.json").read_text())
                Path(directory, "stop_" + state["instance"] + ".request").touch()
            finally:
                thread.join(15)
            self.assertFalse(thread.is_alive())
            self.assertEqual(result, [0])
            self.assertEqual(
                json.loads(Path(directory, "supervisor.json").read_text())["status"], "stopped"
            )
