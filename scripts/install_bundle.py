"""Valida y prepara el respaldo aprobado usando solo la biblioteca estándar."""

import argparse
import hashlib
import json
import os
import re
import stat
import zipfile
from pathlib import Path

from app.runtime import runtime_root

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 128 * 1024 * 1024
TOTAL_LIMIT = 256 * 1024 * 1024
ORACLE_TABLES = (
    "CLIENTE",
    "PLAN_SERVICIO",
    "ESTACION_BASE",
    "CONTRATO",
    "ANTENA",
    "EQUIPO",
    "LINEA",
    "PAGO",
    "SOLICITUD_ATENCION",
    "UBIGEO_PERU",
    "ESTACION_UBIGEO",
    "AUDITORIA_WEB",
)
MONGO_COLLECTIONS = (
    "consumos_servicio",
    "mediciones_senal",
    "registros_conexion",
    "eventos_red",
    "logs_tecnicos",
    "reportes_incidencia",
    "auditoria_web",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_object(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Claves JSON duplicadas.")
            result[key] = value
        return result

    return json.loads(data, object_pairs_hook=unique)


def safe_name(name):
    parts = name.split("/")
    reserved = {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
    if (
        not name
        or any(ord(c) < 32 or c in '<>"|?*' for c in name)
        or "\\" in name
        or ":" in name
        or name.startswith("/")
        or any(
            p in ("", ".", "..") or p.endswith((" ", ".")) or p.split(".")[0].upper() in reserved
            for p in parts
        )
    ):
        raise ValueError("Ruta de respaldo no permitida.")
    return name


def read_bundle(source):
    """Solo devuelve los archivos de datos aprobados; jamás ejecuta código del ZIP."""
    source = Path(source).absolute()
    if source.is_symlink():
        raise ValueError("El paquete no puede ser un enlace.")
    trusted = json_object((ROOT / "config/respaldo_900.json").read_bytes())
    if source.is_dir():
        inventory = (source / "SHA256.json").read_bytes()
        if sha(inventory) != trusted["inventory_sha256"]:
            raise ValueError("El inventario no corresponde al respaldo académico aprobado.")
        entries = json_object(inventory)
        files = {}
        for name in entries:
            safe_name(name)
            path = source / name
            if path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
                raise ValueError("Enlace o ruta fuera del respaldo.")
            if path.stat().st_size > LIMIT:
                raise ValueError("Archivo de respaldo demasiado grande.")
            files[name] = path.read_bytes()
    else:
        with zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            if len(infos) > 4096 or sum(i.file_size for i in infos) > TOTAL_LIMIT:
                raise ValueError("El ZIP supera los límites del instalador.")
            names = [safe_name(i.orig_filename.rstrip("/")) for i in infos]
            if len({n.casefold() for n in names}) != len(names):
                raise ValueError("Entradas ZIP duplicadas o ambiguas.")
            for info in infos:
                if (
                    stat.S_ISLNK(info.external_attr >> 16)
                    or info.flag_bits & 1
                    or info.file_size > LIMIT
                ):
                    raise ValueError("ZIP cifrado, enlace o archivo demasiado grande.")
            candidates = [
                i
                for i in infos
                if i.filename.endswith("SHA256.json")
                and i.file_size < 1024 * 1024
                and sha(archive.read(i)) == trusted["inventory_sha256"]
            ]
            if len(candidates) != 1:
                raise ValueError("No se encontró un único respaldo académico aprobado en el ZIP.")
            selected = candidates[0]
            inventory = archive.read(selected)
            entries = json_object(inventory)
            prefix = selected.filename[: -len("SHA256.json")]
            files = {safe_name(name): archive.read(prefix + name) for name in entries}
    if sum(map(len, files.values())) > TOTAL_LIMIT:
        raise ValueError("El respaldo supera el límite total.")
    for name, entry in entries.items():
        if len(files[name]) != entry["bytes"] or sha(files[name]) != entry["sha256"]:
            raise ValueError("Un archivo del respaldo está alterado: " + name)
    files["SHA256.json"] = inventory
    manifest = json_object(files["manifiesto.json"])
    oracle = json_object(files["metadatos/oracle_datos.json"])
    mongo = json_object(files["metadatos/mongodb.json"])
    structure = json_object(files["metadatos/oracle_estructura.json"])
    if (
        manifest.get("estado") != "RESTAURACION_VERIFICADA"
        or manifest.get("credenciales_incluidas") is not False
        or manifest.get("origen_oracle") != "TELECOM_OWNER"
        or manifest.get("origen_mongo") != "telecom_operaciones"
        or set(oracle) != set(ORACLE_TABLES)
        or set(mongo) != set(MONGO_COLLECTIONS)
        or any(oracle[t]["filas"] != 60 for t in ORACLE_TABLES[:9])
        or any(mongo[c]["documentos"] != 60 for c in MONGO_COLLECTIONS[:6])
        or structure["programas"]
    ):
        raise ValueError("El contenido no corresponde a la muestra académica de 900 registros.")
    return files


def summary(files):
    return {
        "status": "RESPALDO_VERIFICADO",
        "inventory_sha256": sha(files["SHA256.json"]),
        "oracle_business_rows": 540,
        "mongo_business_documents": 360,
        "credentials_included": False,
        "files_verified": len(files) - 1,
    }


def installation_marker(identity, stage):
    path = runtime_root() / "config/installation.json"
    marker = json_object(path.read_bytes().decode("utf-8-sig"))
    if (
        not re.fullmatch(r"[a-f0-9]{32}", identity)
        or marker.get("id") != identity
        or marker.get("stage") != stage
    ):
        raise ValueError("La operación requiere una instalación nueva con su marca válida.")
    return path, marker


def stage_bundle(source, identity):
    marker_path, marker = installation_marker(identity, "PREPARADO")
    files = read_bundle(source)
    destination = runtime_root() / "installation-backup" / identity
    if destination.exists():
        if read_bundle(destination) != files:
            raise ValueError("La copia preparada difiere; no se sobrescribe.")
    else:
        destination.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            path = destination / safe_name(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
    if read_bundle(destination) != files:
        raise ValueError("La copia local del respaldo no pudo verificarse.")
    marker["backup"] = summary(files)
    marker["backup"]["path"] = str(destination)
    temporary = marker_path.with_suffix(".pending")
    temporary.write_text(json.dumps(marker, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(marker_path)
    return summary(files)


def staged_bundle():
    identity = os.environ.get("TELECOM_INSTALLATION_ID", "")
    _, marker = installation_marker(identity, "INICIALIZANDO")
    path = runtime_root() / "installation-backup" / identity
    if marker.get("backup", {}).get("path") != str(path):
        raise ValueError("El respaldo preparado no pertenece a esta instalación.")
    files = read_bundle(path)
    if summary(files)["inventory_sha256"] != marker["backup"]["inventory_sha256"]:
        raise ValueError("La marca y el respaldo no coinciden.")
    return path, files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("check", "stage"))
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--installation-id")
    args = parser.parse_args()
    result = (
        stage_bundle(args.package, args.installation_id or "")
        if args.mode == "stage"
        else summary(read_bundle(args.package))
    )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("No se pudo validar el respaldo: " + type(exc).__name__)
        raise SystemExit(1) from None
