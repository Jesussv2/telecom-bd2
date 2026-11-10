"""Revisión local de archivos e historial; nunca imprime los valores detectados."""

import argparse
import fnmatch
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_PARTS = {
    ".agents",
    ".codex",
    ".aws",
    ".ssh",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "tmp",
    "output",
    "exportaciones",
    "configuracion_privada",
}
PRIVATE_FILES = (
    "credentials*.xml",
    "*.dpapi.xml",
    "*.key",
    "*.pem",
    "*.pfx",
    "*.p12",
    "*.sqlite",
    "*.sqlite3",
    "*.db",
    "*.dmp",
    "*.dump",
    "*.archive",
    "*.archive.gz",
    "id_rsa",
    "id_ed25519",
)
PATTERNS = {
    "token_github": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    "clave_api": re.compile(rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b"),
    "clave_privada_pem": re.compile(
        rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"
    ),
    "credencial_en_uri": re.compile(
        rb"(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql)://[^\s/:]+:[^\s/@{}$]+@"
    ),
    "secreto_en_asignacion": re.compile(
        rb"(?im)^[ \t]*(?:export[ \t]+)?(?:ORACLE_PASSWORD|MONGO_PASSWORD|GITHUB_TOKEN|GH_TOKEN|OPENAI_API_KEY|BD2_[A-Z0-9_]*PASSWORD)[ \t]*=[ \t]*[\"']?([A-Za-z0-9_!+./=-]{12,})"
    ),
}


def forbidden_path(name):
    parts = name.replace("\\", "/").casefold().split("/")
    leaf = parts[-1]
    return (
        any(p in PRIVATE_PARTS for p in parts[:-1])
        or (leaf == ".env" or leaf.startswith(".env."))
        and leaf != ".env.example"
        or any(fnmatch.fnmatchcase(leaf, p) for p in PRIVATE_FILES)
    )


def content_findings(data, known=()):
    findings = [label for label, pattern in PATTERNS.items() if pattern.search(data)]
    if any(secret in data for secret in known):
        findings.append("secreto_local_conocido")
    return findings


def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=ROOT)


def audit(history=False, known=()):
    findings = []
    names = set(
        git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
        .decode()
        .strip("\0")
        .split("\0")
    )
    names.discard("")
    for name in sorted(names):
        file = ROOT / name
        if forbidden_path(name):
            findings.append({"scope": "archivos", "path": name, "rule": "ruta_privada"})
            continue
        if not file.resolve().is_relative_to(ROOT) or file.is_symlink():
            findings.append({"scope": "archivos", "path": name, "rule": "enlace_no_permitido"})
            continue
        if not file.is_file():
            findings.append({"scope": "archivos", "path": name, "rule": "archivo_ausente"})
            continue
        if file.stat().st_size >= 100 * 1024 * 1024:
            findings.append({"scope": "archivos", "path": name, "rule": "archivo_100_mib"})
            continue
        for label in content_findings(file.read_bytes(), known):
            findings.append({"scope": "archivos", "path": name, "rule": label})
    blob_count = 0
    if history:
        objects = {}
        for line in (
            git(
                "-c",
                "core.quotepath=false",
                "rev-list",
                "--objects",
                "--branches",
                "--tags",
                "HEAD",
            )
            .decode()
            .splitlines()
        ):
            oid, _, name = line.partition(" ")
            objects.setdefault(oid, name)
            if name and forbidden_path(name):
                findings.append(
                    {"scope": "historial", "path": name, "object": oid, "rule": "ruta_privada"}
                )
        # Una sola lectura por objeto: incluye blobs que ya no están en HEAD.
        with subprocess.Popen(
            ["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as process:
            try:
                for oid, name in objects.items():
                    process.stdin.write((oid + "\n").encode())
                    process.stdin.flush()
                    header = process.stdout.readline().decode().strip().split()
                    if len(header) != 3:
                        raise RuntimeError("Respuesta Git incompleta.")
                    size = int(header[2])
                    if size >= 100 * 1024 * 1024:
                        raise RuntimeError(
                            "Objeto histórico de 100 MiB o mayor; revisar antes de publicar."
                        )
                    data = process.stdout.read(size)
                    if len(data) != size or process.stdout.read(1) != b"\n":
                        raise RuntimeError("Objeto Git incompleto.")
                    if header[1] == "blob":
                        blob_count += 1
                        for label in content_findings(data, known):
                            findings.append(
                                {"scope": "historial", "path": name, "object": oid, "rule": label}
                            )
            finally:
                process.stdin.close()
                process.stdout.close()
                if process.wait(timeout=10) != 0:
                    raise RuntimeError("No se completó la lectura del historial.")
    return {
        "status": "VERIFICADO" if not findings else "REVISAR_ANTES_DE_PUBLICAR",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "head": git("rev-parse", "HEAD").decode().strip(),
        "working_files_checked": len(names),
        "history_checked": history,
        "history_scope": "HEAD, ramas y etiquetas; excluye referencias internas de herramientas que no se publican.",
        "historical_blobs_checked": blob_count,
        "known_local_patterns_loaded": len(known),
        "known_local_scope": "Claves de perfiles y configuración; no consulta verificadores de usuarios ni sesiones de bases de datos.",
        "findings": findings,
        "values_printed": False,
        "scope_limit": "Patrones y valores conocidos; no certificación ni reconocimiento de texto en imágenes.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--local-secrets", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    known = ()
    if args.local_secrets:
        from scripts.entrega.paquete_final import privacy_patterns

        known = privacy_patterns(include_identities=False)
    result = audit(args.history, known)
    if args.output:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / "docs"):
            raise ValueError("El informe público debe quedar dentro de docs.")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "VERIFICADO" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("Revisión no completada: " + type(exc).__name__)
        raise SystemExit(2) from None
