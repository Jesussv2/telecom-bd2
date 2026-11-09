"""El empaquetado bloquea material privado incluso dentro de archivos comprimidos."""

import gzip
import io
import unittest
import zipfile

from scripts.entrega.paquete_final import inspect_blob


def zipped(data):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("contenido", data)
    return out.getvalue()


class DeliveryPrivacyTests(unittest.TestCase):
    def test_nested_zip_and_gzip_do_not_hide_secret(self):
        secret = b"ClavePrivadaDePrueba_913487"
        data = zipped(gzip.compress(zipped(b"prefix " + secret + b" suffix")))
        with self.assertRaises(RuntimeError) as caught:
            inspect_blob(data, {secret}, "anexo")
        self.assertNotIn(secret.decode(), str(caught.exception))

    def test_utf16_docx_component_is_scanned(self):
        secret = "VerificadorSintetico_124578"
        data = zipped(("campo " + secret).encode("utf-16-le"))
        with self.assertRaises(RuntimeError):
            inspect_blob(data, {secret.encode("utf-16-le")}, "documento.docx")

    def test_schema_field_names_are_allowed_without_values(self):
        data = zipped(b"AUTH_USERS password_hash VARCHAR2 password_parameters")
        inspect_blob(data, {b"OtroValorPrivado_124578"}, "modelo")

    def test_unbounded_nested_archive_is_rejected(self):
        data = b"public"
        for _ in range(8):
            data = zipped(data)
        with self.assertRaises(ValueError):
            inspect_blob(data, set(), "anidado")


if __name__ == "__main__":
    unittest.main()
