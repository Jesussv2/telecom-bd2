"""Paquetes alterados y destinos ocupados se rechazan antes de importar datos."""

import hashlib
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts import install_bundle as bundle
from scripts import install_restore
from scripts import bootstrap_nuevo


class InstallBackupTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / "tmp/install_unit"
        base.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        self.files = {
            "manifiesto.json": json.dumps(
                {
                    "estado": "RESTAURACION_VERIFICADA",
                    "credenciales_incluidas": False,
                    "origen_oracle": "TELECOM_OWNER",
                    "origen_mongo": "telecom_operaciones",
                }
            ).encode(),
            "metadatos/oracle_datos.json": json.dumps(
                {t: {"filas": 60} for t in bundle.ORACLE_TABLES}
            ).encode(),
            "metadatos/mongodb.json": json.dumps(
                {c: {"documentos": 60} for c in bundle.MONGO_COLLECTIONS}
            ).encode(),
            "metadatos/oracle_estructura.json": b'{"programas": []}',
            "oracle/telecom.dmp": b"DUMP SINTETICO PARA PRUEBAS UNITARIAS",
            "mongodb/telecom.archive.gz": b"ARCHIVE SINTETICO PARA PRUEBAS UNITARIAS",
        }
        self.approve_fixture()
        patcher = patch.object(bundle, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def approve_fixture(self):
        inventory = {
            n: {"bytes": len(v), "sha256": hashlib.sha256(v).hexdigest()}
            for n, v in self.files.items()
            if n != "SHA256.json"
        }
        self.files["SHA256.json"] = json.dumps(inventory).encode()
        (self.root / "config/respaldo_900.json").write_text(
            json.dumps({"inventory_sha256": bundle.sha(self.files["SHA256.json"])})
        )

    def archive(self, prefix="05_Exportaciones/", extras=()):
        path = self.root / "respaldo.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in self.files.items():
                archive.writestr(prefix + name, data)
            for name, data in extras:
                info = zipfile.ZipInfo("entrada")
                info.filename = name
                archive.writestr(info, data)
        return path

    def test_full_delivery_selects_only_the_approved_data(self):
        files = bundle.read_bundle(
            self.archive(extras=(("04_Aplicacion/NO_EJECUTAR.py", b"raise Exception()"),))
        )
        self.assertEqual(files, self.files)
        self.assertEqual(bundle.summary(files)["oracle_business_rows"], 540)

    def test_native_archive_and_extracted_directory(self):
        self.assertEqual(bundle.read_bundle(self.archive(prefix="")), self.files)
        folder = self.root / "datos"
        for name, data in self.files.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.assertEqual(bundle.read_bundle(folder), self.files)
        (folder / "oracle/telecom.dmp").write_bytes(b"modificado")
        with self.assertRaises(ValueError):
            bundle.read_bundle(folder)

    def test_modified_dump_is_rejected(self):
        self.files["oracle/telecom.dmp"] = b"modificado"
        with self.assertRaises(ValueError):
            bundle.read_bundle(self.archive())

    def test_recomputed_inventory_is_not_an_approved_backup(self):
        self.files["SHA256.json"] = b"{}"
        with self.assertRaises(ValueError):
            bundle.read_bundle(self.archive())

    def test_unsafe_zip_names_and_collisions(self):
        for name in ("../fuera", "C:/fuera", "a\\b", "a/./b", "NUL.txt", "a."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bundle.read_bundle(self.archive(extras=((name, b"x"),)))
        with self.assertRaises(ValueError):
            bundle.read_bundle(self.archive(extras=(("05_exportaciones/sha256.json", b"x"),)))

    def test_zip_symlink_is_rejected(self):
        path = self.archive()
        info = zipfile.ZipInfo("enlace")
        info.external_attr = 0o120777 << 16
        with zipfile.ZipFile(path, "a") as archive:
            archive.writestr(info, "../fuera")
        with self.assertRaises(ValueError):
            bundle.read_bundle(path)

    def test_expansion_limit(self):
        with patch.object(bundle, "TOTAL_LIMIT", 20), self.assertRaises(ValueError):
            bundle.read_bundle(self.archive())

    def test_wrong_counts_and_programs_are_rejected(self):
        for name, value in (
            (
                "metadatos/oracle_datos.json",
                json.dumps({t: {"filas": 30} for t in bundle.ORACLE_TABLES}).encode(),
            ),
            ("metadatos/oracle_estructura.json", b'{"programas": ["procedimiento"]}'),
        ):
            original = self.files[name]
            self.files[name] = value
            self.approve_fixture()
            with self.assertRaises(ValueError):
                bundle.read_bundle(self.archive())
            self.files[name] = original

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaises(ValueError):
            bundle.json_object(b'{"a": 1, "a": 2}')

    def test_stage_is_bound_to_fresh_profile_and_input_remains_unchanged(self):
        identity = "a" * 32
        marker_path = self.root / "config/installation.json"
        marker_path.write_text(
            json.dumps({"id": identity, "stage": "PREPARADO", "initial_username": "persona.prueba"})
        )
        archive = self.archive()
        digest = bundle.sha(archive.read_bytes())
        with patch.dict(
            os.environ,
            {"TELECOM_RUNTIME_ROOT": str(self.root), "TELECOM_INSTALLATION_ID": identity},
        ):
            bundle.stage_bundle(archive, identity)
            self.assertEqual(bundle.sha(archive.read_bytes()), digest)
            bundle.stage_bundle(
                archive, identity
            )  # Un reintento previo a iniciar motores no regenera claves.
            marker = json.loads(marker_path.read_text())
            marker["stage"] = "INICIALIZANDO"
            marker_path.write_text(json.dumps(marker))
            self.assertEqual(bundle.staged_bundle()[1], self.files)
            with self.assertRaises(ValueError):
                bundle.stage_bundle(archive, identity)
            with (
                patch.dict(os.environ, {"TELECOM_INSTALLATION_ID": "b" * 32}),
                self.assertRaises(ValueError),
            ):
                bundle.staged_bundle()

    def test_occupied_destinations_are_rejected_before_import(self):
        admin, client = MagicMock(), MagicMock()
        cur = admin.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect = [(1,), (1,)]
        with patch.object(install_restore.native, "datapump") as pump:
            with self.assertRaises(ValueError):
                install_restore.require_empty(admin, client, "TELECOM_OWNER", "telecom_operaciones")
            pump.assert_not_called()
        cur.fetchone.side_effect = [(1,), (0,)]
        client.__getitem__.return_value.list_collection_names.return_value = ["existente"]
        with self.assertRaises(ValueError):
            install_restore.require_empty(admin, client, "TELECOM_OWNER", "telecom_operaciones")

    def bootstrap_fixture(self, backup):
        identity = "c" * 32
        marker = {"id": identity, "stage": "INICIALIZANDO"}
        if backup:
            marker["backup"] = {"path": "copia verificada"}
        (self.root / "config/installation.json").write_text(json.dumps(marker))
        (self.root / "config/runtime.json").write_text(json.dumps({"DockerExe": "docker.exe"}))
        return identity

    def test_backup_bootstrap_imports_instead_of_seeding(self):
        identity = self.bootstrap_fixture(True)
        with (
            patch.dict(
                os.environ,
                {
                    "TELECOM_RUNTIME_ROOT": str(self.root),
                    "TELECOM_INSTALLATION_ID": identity,
                    "WEB_DB_CONFIG": '{"reader":{"mongo_password":"prueba"}}',
                    "BD2_MONGO_ADMIN_PASSWORD": "prueba",
                },
            ),
            patch.object(bootstrap_nuevo, "staged_bundle"),
            patch.object(bootstrap_nuevo, "run") as initialize,
            patch.object(bootstrap_nuevo.subprocess, "run") as command,
            patch.object(bootstrap_nuevo, "MongoClient"),
            patch.object(install_restore, "restore_new_installation") as restore,
            patch.object(install_restore, "verify_new_installation") as verify,
        ):
            command.return_value.returncode = 0
            command.return_value.stdout = identity
            bootstrap_nuevo.main()
            restore.assert_called_once()
            verify.assert_called_once()
            self.assertNotIn(
                unittest.mock.call("scripts/implementar_bases.py", "--apply"),
                initialize.call_args_list,
            )

    def test_normal_bootstrap_keeps_the_original_demo(self):
        identity = self.bootstrap_fixture(False)
        with (
            patch.dict(
                os.environ,
                {
                    "TELECOM_RUNTIME_ROOT": str(self.root),
                    "TELECOM_INSTALLATION_ID": identity,
                    "WEB_DB_CONFIG": '{"reader":{"mongo_password":"prueba"}}',
                    "BD2_MONGO_ADMIN_PASSWORD": "prueba",
                },
            ),
            patch.object(bootstrap_nuevo, "run") as initialize,
            patch.object(bootstrap_nuevo.subprocess, "run") as command,
            patch.object(bootstrap_nuevo, "MongoClient"),
            patch.object(install_restore, "restore_new_installation") as restore,
        ):
            command.return_value.returncode = 0
            command.return_value.stdout = identity
            bootstrap_nuevo.main()
            initialize.assert_any_call("scripts/implementar_bases.py", "--apply")
            restore.assert_not_called()

    def test_foreign_container_is_rejected_before_initialization(self):
        identity = self.bootstrap_fixture(True)
        with (
            patch.dict(
                os.environ,
                {"TELECOM_RUNTIME_ROOT": str(self.root), "TELECOM_INSTALLATION_ID": identity},
            ),
            patch.object(bootstrap_nuevo, "staged_bundle"),
            patch.object(bootstrap_nuevo, "run") as initialize,
            patch.object(bootstrap_nuevo.subprocess, "run") as command,
        ):
            command.return_value.returncode = 0
            command.return_value.stdout = "otro-contenedor"
            with self.assertRaises(RuntimeError):
                bootstrap_nuevo.main()
            initialize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
