"""El respaldo de identidades debe detectar alteraciones antes de acceder a Oracle."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from scripts.private_crypto import decrypt_files, encrypt


class PrivateBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)
        self.key = AESGCM.generate_key(bit_length=256)
        self.manifest = {'tag':'a'*12, 'files':{}}
        for name in ['identidades.dmp.aes','metadatos.json.aes','exportacion.log.aes']:
            self.manifest['files'][name] = encrypt(self.path, name, b'Verificador sintetico privado!', self.key, self.manifest['tag'])

    def tearDown(self):
        self.temp.cleanup()

    def test_ciphertext_roundtrip_and_no_plaintext_on_disk(self):
        with patch('scripts.private_crypto.load_key', return_value=self.key):
            result = decrypt_files(self.path, self.manifest)
        self.assertEqual(result['identidades.dmp.aes'], b'Verificador sintetico privado!')
        self.assertNotIn(b'Verificador sintetico privado!', (self.path/'identidades.dmp.aes').read_bytes())

    def test_corruption_rejected_before_loading_private_key(self):
        (self.path/'identidades.dmp.aes').write_bytes(b'alterado')
        with patch('scripts.private_crypto.load_key') as key:
            with self.assertRaisesRegex(ValueError, 'alterado'):
                decrypt_files(self.path, self.manifest)
            key.assert_not_called()

    def test_forged_checksum_cannot_bypass_authenticated_encryption(self):
        path = self.path/'identidades.dmp.aes'
        data = bytearray(path.read_bytes());data[0] ^= 1;path.write_bytes(data)
        self.manifest['files'][path.name]['sha256'] = hashlib.sha256(data).hexdigest()
        with patch('scripts.private_crypto.load_key', return_value=self.key):
            with self.assertRaises(InvalidTag):
                decrypt_files(self.path, self.manifest)

    def test_missing_or_unexpected_file_rejected(self):
        self.manifest['files']['../fuera'] = self.manifest['files'].pop('metadatos.json.aes')
        with self.assertRaisesRegex(ValueError, 'inesperados'):
            decrypt_files(self.path, self.manifest)
