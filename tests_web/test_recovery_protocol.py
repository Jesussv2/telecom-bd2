"""Bloqueo de respaldos alterados antes de abrir conexiones o ejecutar DDL."""

import base64
import hashlib
import io
import json
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from cryptography.exceptions import InvalidTag
from scripts import recovery_crypto as crypto
from scripts.recovery_restore import restore
from scripts.recovery_storage import create_stage, remove_stage


class RecoveryProtocol(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / "tmp/recovery_unit"
        base.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / "respaldo"
        self.bundle.mkdir()
        self.key_folder = self.root / "claves"
        self.saved = {}
        patches = [
            patch.object(crypto, "protect_folder"),
            patch.object(crypto, "save_key", side_effect=lambda p, k: self.saved.update(key=k)),
            patch.object(crypto, "load_key", side_effect=lambda p: self.saved["key"]),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        self.files = {name: ("Privado: " + name + " · Perú").encode() for name in crypto.REQUIRED}
        self.key = crypto.seal(
            self.bundle, self.files, {"tag": "a" * 12, "scn": 1234}, self.key_folder
        )

    def manifest(self, update):
        file = self.bundle / "manifiesto.json"
        data = json.loads(file.read_bytes())
        update(data)
        file.write_bytes(crypto.canonical(data))

    def test_roundtrip_and_key_outside_bundle(self):
        self.assertEqual(crypto.open_bundle(self.bundle, self.key), self.files)
        self.assertEqual(crypto.open_bundle(self.bundle), self.files)
        self.assertFalse(self.key.is_relative_to(self.bundle))
        self.assertNotIn(b"Privado", (self.bundle / "respaldo.aes").read_bytes())

    def test_corrupt_cipher_rejected_before_database(self):
        file = self.bundle / "respaldo.aes"
        file.write_bytes(file.read_bytes()[:-1])
        with patch("scripts.recovery_restore.native.oracle") as connect:
            with self.assertRaises(ValueError):
                restore(self.bundle, self.root, self.key)
            connect.assert_not_called()

    def test_modified_cipher_with_recalculated_hash_still_rejected(self):
        file = self.bundle / "respaldo.aes"
        data = bytearray(file.read_bytes())
        data[0] ^= 1
        file.write_bytes(data)
        self.manifest(lambda m: m.update(sha256=hashlib.sha256(data).hexdigest()))
        with self.assertRaises(InvalidTag):
            crypto.open_bundle(self.bundle, self.key)

    def test_manifest_cut_authenticated(self):
        self.manifest(lambda m: m["authenticated"].update(scn=9999))
        with self.assertRaises(InvalidTag):
            crypto.open_bundle(self.bundle, self.key)

    def test_wrong_portable_key(self):
        self.key.write_text(base64.b64encode(b"x" * 32).decode())
        with self.assertRaises(InvalidTag):
            crypto.open_bundle(self.bundle, self.key)

    def test_missing_required_payload(self):
        with self.assertRaises(ValueError):
            crypto.unpack(crypto.pack({"oracle.dmp": b"data"}), crypto.REQUIRED)

    def test_duplicate_payload_rejected(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as file:
            file.writestr("same", "a")
            with self.assertWarns(UserWarning):
                file.writestr("same", "b")
        with self.assertRaises(ValueError):
            crypto.unpack(data.getvalue())

    def test_unsafe_paths_rejected(self):
        for name in ("../fuera", "/absoluto", "C:/fuera", "a\\b", "a/./b", "a//b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                crypto.pack({name: b"invalid"})

    def test_expansion_limit(self):
        data = crypto.pack({"big": b"a" * 1000})
        with patch.object(crypto, "LIMIT", 500), self.assertRaises(ValueError):
            crypto.unpack(data)

    def test_nonce_and_tag_validation(self):
        self.manifest(
            lambda m: m["authenticated"].update(nonce=base64.b64encode(b"short").decode())
        )
        with self.assertRaises(ValueError):
            crypto.open_bundle(self.bundle, self.key)

    def test_windows_name_collisions_rejected(self):
        for files in (
            {"A": b"a", "a": b"b"},
            {"NUL.txt": b"a"},
            {"folder./f": b"b"},
            {"f ": b"b"},
        ):
            with self.subTest(names=list(files)), self.assertRaises(ValueError):
                crypto.pack(files)

    def test_source_fingerprint_includes_nested_values(self):
        from scripts.recovery_capture import source_digest

        first = {"oracle": {"count": 1, "sha256": "a"}, "mongo": {"count": 2}}
        changed = {"oracle": {"count": 1, "sha256": "b"}, "mongo": {"count": 2}}
        reordered = {"mongo": {"count": 2}, "oracle": {"sha256": "a", "count": 1}}
        self.assertNotEqual(source_digest(first), source_digest(changed))
        self.assertEqual(source_digest(first), source_digest(reordered))

    def test_owned_readonly_stage_cleanup(self):
        with (
            patch("scripts.recovery_storage.runtime_root", return_value=self.root),
            patch("scripts.recovery_storage.protect_folder"),
        ):
            path = create_stage("b" * 12)
            file = path / "temporal"
            file.write_text("test")
            file.chmod(stat.S_IREAD)
            remove_stage(path, "b" * 12)
            self.assertFalse(path.exists())

    def test_cleanup_refuses_other_paths(self):
        with patch("scripts.recovery_storage.runtime_root", return_value=self.root):
            with self.assertRaises(ValueError):
                remove_stage(self.bundle, "c" * 12)
            self.assertTrue(self.bundle.exists())

    def test_windows_powershell_environment_separated(self):
        from scripts.desktop_config import powershell

        with patch("scripts.desktop_config.subprocess.run") as process:
            process.return_value.returncode = 0
            process.return_value.stdout = "ok"
            self.assertEqual(powershell("test", dict(os.environ, PSModulePath="module-v7")), "ok")
            self.assertNotIn(
                "psmodulepath",
                {key.casefold() for key in process.call_args.kwargs["env"]},
            )
            self.assertEqual(process.call_args.kwargs["timeout"], 60)


if __name__ == "__main__":
    unittest.main()
