"""Un respaldo alterado debe rechazarse antes de abrir conexiones o crear destinos."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import respaldos


class BackupSafetyTests(unittest.TestCase):
    def setUp(self):
        folder = respaldos.ROOT / 'exportaciones'
        folder.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='test_integridad_', dir=folder)
        self.path = Path(self.temp.name)
        for name in ['manifiesto.json', 'oracle/telecom.dmp', 'mongodb/telecom.archive.gz',
                     'metadatos/oracle_datos.json', 'metadatos/oracle_estructura.json',
                     'metadatos/mongodb.json', 'metadatos/seguridad_sin_claves.json']:
            file = self.path / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'fixture')
        respaldos.seal(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_corrupted_archive_rejected_before_database_access(self):
        (self.path / 'oracle/telecom.dmp').write_bytes(b'alterado')
        with patch('scripts.respaldos.oracle') as connection:
            with self.assertRaisesRegex(RuntimeError, 'Integridad incorrecta'):
                respaldos.restore_package(self.path)
            connection.assert_not_called()

    def test_missing_required_hash_rejected(self):
        path = self.path / 'SHA256.json'
        records = json.loads(path.read_text(encoding='utf-8'))
        records.pop('mongodb/telecom.archive.gz')
        path.write_text(json.dumps(records), encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'obligatorios'):
            respaldos.verify_files(self.path)

    def test_integrity_file_cannot_read_outside_package(self):
        path = self.path / 'SHA256.json'
        records = json.loads(path.read_text(encoding='utf-8'))
        records['../../requirements.txt'] = {'bytes': 0, 'sha256': '0' * 64}
        path.write_text(json.dumps(records), encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'no permitido'):
            respaldos.verify_files(self.path)

    def test_package_outside_export_directory_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exportaciones'):
            respaldos.package_path(respaldos.ROOT / 'app')

    def test_failed_recheck_preserves_previous_certificate(self):
        for name in ['metadatos/oracle_datos.json', 'metadatos/oracle_estructura.json', 'metadatos/mongodb.json']:
            (self.path / name).write_text('{}', encoding='utf-8')
        (self.path / 'manifiesto.json').write_text('{"estado":"RESTAURACION_VERIFICADA"}', encoding='utf-8')
        certificate = self.path / 'verificacion/restauracion.json'
        certificate.parent.mkdir()
        certificate.write_text('{"estado":"VERIFICADO","intento":"anterior"}', encoding='utf-8')
        original = certificate.read_bytes()
        respaldos.seal(self.path)
        with patch('scripts.respaldos.oracle') as connection, patch('scripts.respaldos.mongo') as client, \
             patch('scripts.respaldos.oracle_snapshot', return_value={}), \
             patch('scripts.respaldos.mongo_snapshot', return_value={}), \
             patch('scripts.respaldos.security', return_value={}), \
             patch('scripts.respaldos.write_server_file', side_effect=RuntimeError('transferencia interrumpida')):
            cursor = connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = (0,)
            cursor.fetchall.return_value = []
            client.return_value.__enter__.return_value.list_database_names.return_value = []
            with self.assertRaisesRegex(RuntimeError, 'transferencia interrumpida'):
                respaldos.restore_package(self.path)
        self.assertEqual(certificate.read_bytes(), original)
        attempts = list((self.path / 'verificacion').glob('intento_*/restauracion.json'))
        self.assertEqual(len(attempts), 1)
        failed = json.loads(attempts[0].read_text(encoding='utf-8'))
        self.assertEqual(failed['estado'], 'FALLIDO')
        self.assertTrue(failed['cuenta_oracle_destino_bloqueada'])
        respaldos.verify_files(self.path)
