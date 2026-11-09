"""Sobre privado de recuperación: AES-GCM, índice autenticado y clave separada."""

import base64
import hashlib
import io
import json
import os
import re
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from scripts.private_crypto import load_key, save_key, protect_folder

LIMIT = 256 * 1024 * 1024
REQUIRED = {
    "oracle.dmp",
    "identidades.dmp",
    "mongo.archive.gz",
    "metadata.json",
    "configuracion.json",
    "codigo.zip",
    "oracle.log",
    "identidades.log",
    "mongo.log",
}


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def unpack(data, required=None):
    """Valida todo antes de devolver bytes; nunca extrae rutas del archivo."""
    if len(data) > LIMIT:
        raise ValueError("Archivo demasiado grande.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        records = archive.infolist()
        names = [row.filename for row in records]
        if len(names) != len(set(names)) or sum(r.file_size for r in records) > LIMIT:
            raise ValueError("Archivo duplicado o expansión excesiva.")
        for name in names:
            parts = name.split("/")
            if (
                not name
                or "\\" in name
                or ":" in name
                or any(p in ("", ".", "..") for p in parts)
            ):
                raise ValueError("Ruta no permitida en el respaldo.")
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("Rutas equivalentes en Windows.")
        reserved = {"CON", "PRN", "AUX", "NUL"} | {
            f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)
        }
        if any(
            part != part.rstrip(" .") or part.split(".")[0].upper() in reserved
            for name in names
            for part in name.split("/")
        ):
            raise ValueError("Nombre no permitido en Windows.")
        if required is not None and set(names) != required:
            raise ValueError("Contenido incompleto o inesperado.")
        return {name: archive.read(name) for name in names}


def pack(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    result = output.getvalue()
    unpack(result, set(files))
    return result


def seal(path, files, core, key_folder):
    if set(files) != REQUIRED:
        raise ValueError("El respaldo operativo está incompleto.")
    key = AESGCM.generate_key(bit_length=256)
    key_folder.mkdir(parents=True, exist_ok=True)
    protect_folder(key_folder)
    portable = key_folder / (core["tag"] + ".key")
    # CreateNew evita sustituir una clave anterior. Su carpeta tiene ACL privada.
    with portable.open("x", encoding="ascii") as stream:
        stream.write(base64.b64encode(key).decode())
    save_key(path / "clave.dpapi.xml", key)
    nonce = os.urandom(12)
    aad = {
        **core,
        "format": "telecom-operativo-v1",
        "nonce": base64.b64encode(nonce).decode(),
    }
    encrypted = AESGCM(key).encrypt(nonce, pack(files), canonical(aad))
    (path / "respaldo.aes").write_bytes(encrypted)
    manifest = {
        "authenticated": aad,
        "bytes": len(encrypted),
        "sha256": hashlib.sha256(encrypted).hexdigest(),
    }
    (path / "manifiesto.json").write_bytes(canonical(manifest))
    if open_bundle(path, portable) != files or open_bundle(path) != files:
        raise RuntimeError("No se verificó el cifrado por ambas vías.")
    return portable


def open_bundle(path, key_file=None):
    path = Path(path).resolve()
    manifest = json.loads((path / "manifiesto.json").read_bytes())
    core = manifest["authenticated"]
    if core.get("format") != "telecom-operativo-v1" or not re.fullmatch(
        "[a-f0-9]{12}", core.get("tag", "")
    ):
        raise ValueError("Formato de respaldo no permitido.")
    encrypted_path = path / "respaldo.aes"
    if encrypted_path.stat().st_size > LIMIT:
        raise ValueError("Respaldo demasiado grande.")
    encrypted = encrypted_path.read_bytes()
    if (
        len(encrypted) != manifest["bytes"]
        or hashlib.sha256(encrypted).hexdigest() != manifest["sha256"]
    ):
        raise ValueError("Respaldo incompleto o alterado.")
    key = (
        base64.b64decode(
            Path(key_file).read_text(encoding="ascii").strip(), validate=True
        )
        if key_file
        else load_key(path / "clave.dpapi.xml")
    )
    if len(key) != 32:
        raise ValueError("Clave de recuperación inválida.")
    nonce = base64.b64decode(core["nonce"], validate=True)
    if len(nonce) != 12:
        raise ValueError("Nonce inválido.")
    clear = AESGCM(key).decrypt(nonce, encrypted, canonical(core))
    return unpack(clear, REQUIRED)
