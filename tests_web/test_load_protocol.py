"""Protecciones del volumen, del instrumento y de la interpretación de la carga."""

import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.metadata import fields
from tests_support.load_data import fixture
from tests_support.load_http import percentile, Measurements


class LoadProtocolTests(unittest.TestCase):
    def test_pdf_preserves_rows_order_unicode_and_literal_markup(self):
        from pypdf import PdfReader
        from web_api.report_export import pdf_bytes

        report = {
            "title": "Prueba de exportación",
            "description": "Contenido literal y paginación",
            "generated_at": "2026-11-08T12:00:00+00:00",
            "total": 80,
            "summary": [{"label": "Registros", "value": 80}],
            "columns": [
                {"key": "operacion", "label": "Operación"},
                {"key": "cliente", "label": "Cliente"},
            ],
            "rows": [
                {"operacion": f"REG-{i:04d}", "cliente": "José <dato literal> & información"}
                for i in range(80)
            ],
        }
        reader = PdfReader(io.BytesIO(pdf_bytes(report)))
        text = " ".join(page.extract_text() for page in reader.pages)
        self.assertGreater(len(reader.pages), 1)
        import re

        self.assertEqual(re.findall(r"REG-\d{4}", text), [f"REG-{i:04d}" for i in range(80)])
        self.assertEqual(text.count("<dato literal>"), 80)
        self.assertIn("José", text)
        self.assertTrue(all("Operación" in page.extract_text() for page in reader.pages))

    def test_pdf_worker_removes_database_credentials(self):
        from web_api.export_worker import initialize

        with patch.dict(
            "os.environ",
            {
                "WEB_DB_CONFIG": "private",
                "BD2_ORACLE_ADMIN_PASSWORD": "private",
                "ORACLE_PASSWORD": "private",
                "TELECOM_FONT_DIR": "fuentes",
            },
        ):
            initialize()
            import os

            self.assertNotIn("WEB_DB_CONFIG", os.environ)
            self.assertNotIn("ORACLE_PASSWORD", os.environ)
            self.assertEqual(os.environ["TELECOM_FONT_DIR"], "fuentes")

    def test_full_volume_has_unique_keys_and_valid_references(self):
        rows, docs = fixture(3000)
        ids = {name: {row[0] for row in records} for name, records in rows.items()}
        self.assertEqual({len(records) for records in [*rows.values(), *docs.values()]}, {3000})
        for name, records in rows.items():
            self.assertEqual(len(ids[name]), 3000)
            for index, (key, spec) in enumerate(fields(name).items()):
                if spec.get("ref"):
                    self.assertTrue(all(row[index] in ids[spec["ref"][0]] for row in records))
        for records in docs.values():
            self.assertEqual(len({row["_id"] for row in records}), 3000)
        self.assertEqual(len({row[2] for row in rows["CLIENTE"]}), 3000)
        self.assertEqual(len({row[2] for row in rows["LINEA"]}), 3000)
        self.assertEqual(docs["registros_conexion"][-1]["id_linea"], 3000)
        self.assertEqual(docs["reportes_incidencia"][-1]["recursos"]["id_antena"], [3000])

    def test_generation_is_deterministic_and_rejects_unknown_size(self):
        self.assertEqual(fixture(60), fixture(60))
        with self.assertRaises(ValueError):
            fixture(61)

    def test_nearest_rank_percentiles_retain_slow_tail(self):
        self.assertEqual(percentile(list(range(1, 101)), 0.95), 95)
        self.assertEqual(percentile([1, 10000], 0.99), 10000)
        self.assertIsNone(percentile([], 0.95))

    def test_warmup_excluded_and_expected_conflicts_are_not_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            measure = Measurements(Path(directory) / "sample.csv.gz")
            try:
                measure.record("ficha", 99999, 200, None, 1)
                measure.enabled = True
                measure.record("conflicto_oracle", 50, 409, None, 1)
                measure.record("ficha", 20, 503, "HTTP_STATUS", 1)
                result = measure.summary(10)
                self.assertEqual(result["requests"], 2)
                self.assertEqual(result["expected_conflicts"], 1)
                self.assertEqual(result["unexpected_errors"], 1)
                self.assertFalse(
                    next(row for row in result["operations"] if row["operation"] == "ficha")[
                        "passed"
                    ]
                )
            finally:
                measure.close()

    def test_instrumented_server_refuses_nonisolated_configuration(self):
        from tests_support.load_server import create_app

        with (
            patch.dict(
                "os.environ",
                {
                    "WEB_DB_CONFIG": json.dumps({"operator": {"oracle_user": "TELECOM_APP"}}),
                    "BD2_TEST_RUN_ID": "",
                },
            ),
            patch("tests_support.load_server.application") as application,
        ):
            with self.assertRaises(RuntimeError):
                create_app()
            application.assert_not_called()
