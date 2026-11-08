"""La guarda debe fallar antes de abrir una conexión a la demostración."""
import json
import os
import unittest
from unittest.mock import patch
from tests_support.safety import require_isolated


class IsolationGuardTests(unittest.TestCase):
    def test_direct_integration_is_rejected_without_run_marker(self):
        with patch.dict(os.environ, {'BD2_TEST_RUN_ID': ''}):
            with self.assertRaises(RuntimeError):
                require_isolated()

    def test_demo_credentials_are_rejected_even_with_a_test_marker(self):
        with patch.dict(os.environ, {'BD2_TEST_RUN_ID':'a'*12,'WEB_DB_CONFIG':json.dumps({'operator':{'oracle_user':'TELECOM_APP'}})}):
            with self.assertRaises(RuntimeError):
                require_isolated()

    def test_schema_identifiers_reject_sql_fragments(self):
        from app.database import schema_name
        with patch.dict(os.environ, {'TEST_SCHEMA_NAME':'TELECOM_OWNER; DROP USER X'}):
            with self.assertRaises(ValueError):
                schema_name('TEST_SCHEMA_NAME','TELECOM_OWNER')
