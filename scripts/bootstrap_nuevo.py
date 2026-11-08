"""Inicializa exclusivamente una instalación nueva marcada y con claves propias."""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import OperationFailure
from app.runtime import runtime_root

ROOT = Path(__file__).resolve().parents[1]


def run(*command):
    result = subprocess.run([sys.executable, *command], cwd=ROOT, check=False)
    if result.returncode:
        raise RuntimeError("No se completó una etapa de inicialización.")


def main():
    marker = json.loads(
        (runtime_root() / "config/installation.json").read_text(encoding="utf-8-sig")
    )
    identity = os.environ.get("TELECOM_INSTALLATION_ID", "")
    if (
        not re.fullmatch("[a-f0-9]{32}", identity)
        or marker.get("id") != identity
        or marker.get("stage") != "INICIALIZANDO"
    ):
        raise RuntimeError("No se inicializa un perfil existente o sin marca de instalación nueva.")
    run("scripts/preparar_oracle.py")
    options = dict(
        host="127.0.0.1", port=27018, directConnection=True, serverSelectionTimeoutMS=2000
    )
    with MongoClient(**options) as client:
        try:
            client.admin.command(
                {
                    "replSetInitiate": {
                        "_id": "bd2rs",
                        "members": [{"_id": 0, "host": "localhost:27018"}],
                    }
                }
            )
        except OperationFailure as exc:
            if exc.code != 23:
                raise
        for _ in range(60):
            if client.admin.command("hello").get("isWritablePrimary"):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("MongoDB no eligió un nodo primario.")
        client.admin.command(
            "createUser",
            "bd2_admin",
            pwd=os.environ["BD2_MONGO_ADMIN_PASSWORD"],
            roles=[{"role": "root", "db": "admin"}],
        )
    os.environ["BD2_MONGO_READER_PASSWORD"] = json.loads(os.environ["WEB_DB_CONFIG"])["reader"][
        "mongo_password"
    ]
    run("scripts/preparar_mongo.py")
    run("scripts/implementar_bases.py", "--apply")
    for name in [
        "Preparar-Aplicacion.ps1",
        "Preparar-Ubicaciones.ps1",
        "Preparar-Auditoria.ps1",
        "Preparar-Operacion.ps1",
    ]:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "scripts" / name),
            ],
            cwd=ROOT,
            check=False,
        )
        if result.returncode:
            raise RuntimeError("No se completó la preparación auxiliar.")
    print(
        "Instalación nueva inicializada con 30 registros por entidad. Las cuentas elegirán su clave al ingresar."
    )


if __name__ == "__main__":
    main()
