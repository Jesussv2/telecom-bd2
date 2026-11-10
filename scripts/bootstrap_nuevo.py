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
from scripts.install_bundle import staged_bundle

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
    backup = marker.get("backup") is not None
    if backup:
        staged_bundle()  # Verifica de nuevo antes de la primera conexión a los motores.
    # El contenedor debe ser el creado por esta instalación, nunca otro ya existente.
    settings = json.loads((runtime_root() / "config/runtime.json").read_text(encoding="utf-8-sig"))
    container = subprocess.run(
        [
            settings["DockerExe"],
            "container",
            "inspect",
            "bd2-oracle",
            "--format",
            '{{index .Config.Labels "telecom.installation"}}',
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if container.returncode or container.stdout.strip() != identity:
        raise RuntimeError("Oracle no pertenece a esta instalación nueva.")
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
    if backup:
        from scripts.install_restore import restore_new_installation

        restore_new_installation()
    else:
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
    if backup:
        from scripts.install_restore import verify_new_installation

        verify_new_installation()
    count = 60 if backup else 30
    print(
        f"Instalación nueva inicializada con {count} registros por entidad. La cuenta personal elegirá su clave al ingresar."
    )


if __name__ == "__main__":
    main()
