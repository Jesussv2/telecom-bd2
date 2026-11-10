"""El repositorio conserva fuentes verificables y bloquea material privado reconocible."""

import json
import unittest

from scripts.revisar_repositorio import content_findings, forbidden_path


class RepositoryReadiness(unittest.TestCase):
    def test_private_paths_and_public_example(self):
        for name in (
            ".env",
            ".env.local",
            "config/credentials.xml",
            "config/replica.key",
            "exportaciones/a/b.json",
            ".agents/skills/data.md",
        ):
            with self.subTest(name=name):
                self.assertTrue(forbidden_path(name))
        self.assertFalse(forbidden_path(".env.example"))
        self.assertFalse(forbidden_path("docs/INSTALAR_DESDE_GITHUB.md"))

    def test_detects_tokens_without_returning_the_value(self):
        secret = "gh" + "p_" + "A" * 36
        findings = content_findings(secret.encode())
        self.assertIn("token_github", findings)
        self.assertNotIn(secret, json.dumps(findings))
        self.assertIn(
            "secreto_local_conocido", content_findings(b"dato privado", {b"dato privado"})
        )

    def test_empty_env_values_are_not_taken_from_the_next_line(self):
        self.assertEqual(
            content_findings(b"ORACLE_PASSWORD=\nMONGO_HOST=127.0.0.1\nMONGO_PASSWORD=\n"), []
        )


if __name__ == "__main__":
    unittest.main()
