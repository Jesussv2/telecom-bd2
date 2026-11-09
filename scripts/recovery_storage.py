"""Área privada local fuera de OneDrive para claves y archivos en claro temporales."""

import os
import re
import shutil
import stat
from pathlib import Path

from app.runtime import runtime_root
from scripts.private_crypto import protect_folder


def create_stage(tag):
    if not re.fullmatch("[a-f0-9]{12}", tag):
        raise ValueError("Identificador temporal inválido.")
    base = runtime_root() / "recovery-staging"
    base.mkdir(parents=True, exist_ok=True)
    protect_folder(base)
    path = base / tag
    path.mkdir(exist_ok=False)
    protect_folder(path)
    return path


def remove_stage(path, tag):
    path = path.resolve()
    base = (runtime_root() / "recovery-staging").resolve()
    if not re.fullmatch("[a-f0-9]{12}", tag) or path.parent != base or path.name != tag:
        raise ValueError("Limpieza fuera del temporal propio.")

    def retry(function, item, exc):
        target = Path(item).resolve()
        if not target.is_relative_to(path) or not isinstance(exc, PermissionError):
            raise exc
        os.chmod(target, stat.S_IWRITE)
        function(item)

    shutil.rmtree(path, onexc=retry)
