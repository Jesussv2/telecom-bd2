"""Paquete académico trazable; exportaciones públicas y fuentes sin perfiles privados."""

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
TEAM = json.loads(Path(__file__).with_name("equipo.json").read_text(encoding="utf-8"))
EDITION = TEAM["edition"]
DOCUMENTS = OUT / ("entrega_" + EDITION)
BUNDLE = OUT / ("paquete_academico_" + EDITION)
CURRENT_GUIDES = {
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "ENTREGA_ACADEMICA.md",
    "GUION_SUSTENTACION.md",
    "PLAN_CORRECCIONES.md",
    "SEGURIDAD_DE_ACCESO.md",
    "COMPARACION_ESCRITORIO.md",
    "INSTALACION_WINDOWS.md",
    "PRUEBAS_AISLADAS.md",
    "INTEGRIDAD_DE_DATOS.md",
    "NUMEROS_EXACTOS.md",
    "OPERACION_WEB.md",
    "OPERACION_Y_MANTENIMIENTO.md",
    "RECUPERACION_OPERATIVA.md",
    "RENDIMIENTO_OPERACION.md",
    "RENDIMIENTO_PROTOCOLO.md",
    "RENDIMIENTO_RESULTADOS.md",
    "DATOS_PERU.md",
    "RESPALDOS_Y_RESTAURACION.md",
    "VERSION_WEB.md",
    "DESIGN.md",
    "CIERRE_H08_H13.md",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def copy(source, destination):
    if source.is_symlink() or not source.resolve().is_relative_to(ROOT):
        raise ValueError("Archivo fuera del proyecto.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def privacy_patterns(include_identities=True):
    """Obtiene valores privados en memoria; no escribe el inventario de secretos."""
    from scripts.desktop_config import load_profile
    from scripts.private_crypto import load_key
    from app.runtime import runtime_root
    import oracledb

    values = set()

    def collect(item):
        if isinstance(item, dict):
            for key, value in item.items():
                if "password" in key.lower() and isinstance(value, str) and len(value) >= 12:
                    values.add(value)
                else:
                    collect(value)
        elif isinstance(item, list):
            for value in item:
                collect(value)

    for key, value in os.environ.items():
        if "PASSWORD" in key.upper() and len(value) >= 12:
            values.add(value)
    for name in ("WEB_DB_CONFIG", "WEB_LOGIN_CONFIG", "WEB_AUTH_CONFIG"):
        collect(json.loads(os.environ[name]))
    collect(load_profile())
    if include_identities:
        with (
            oracledb.connect(**json.loads(os.environ["WEB_AUTH_CONFIG"])) as conn,
            conn.cursor() as cur,
        ):
            cur.execute("SELECT salt,password_hash FROM TELECOM_AUTH_OWNER.AUTH_USERS")
            for row in cur:
                values.update(row)
            cur.execute("SELECT token_hash,csrf FROM TELECOM_AUTH_OWNER.AUTH_SESSIONS")
            for row in cur:
                values.update(row)
    for file in (runtime_root() / "config/recovery-keys").glob("*.key"):
        values.add(file.read_text().strip())
    replica = runtime_root() / "config/mongodb-replica.key"
    if replica.exists():
        values.add(replica.read_text().strip())
    # También contrasta el material AES, sin publicarlo.
    latest = ROOT / "exportaciones/operativos_privados/ultimo.txt"
    if latest.exists():
        key = load_key(Path(latest.read_text(encoding="utf-8").strip()) / "clave.dpapi.xml")
    else:
        key = b""
    patterns = {
        v.encode(encoding) for v in values if len(v) >= 12 for encoding in ("utf-8", "utf-16-le")
    }
    if key:
        patterns.add(key)
    if len(patterns) < 20:
        raise RuntimeError("No se cargaron los materiales privados para la revisión.")
    return patterns


def inspect_blob(data, patterns, label, depth=0):
    if depth > 6 or len(data) > 256 * 1024 * 1024:
        raise ValueError("Archivo demasiado grande o anidamiento excesivo: " + label)
    if any(p in data for p in patterns):
        raise RuntimeError("Material privado detectado en " + label)
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(r.file_size for r in archive.infolist()) > 256 * 1024 * 1024:
                raise ValueError("Expansión excesiva: " + label)
            for row in archive.infolist():
                if not row.is_dir():
                    inspect_blob(
                        archive.read(row),
                        patterns,
                        label + "/" + row.filename,
                        depth + 1,
                    )
    elif data.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            clear = stream.read(256 * 1024 * 1024 + 1)
        inspect_blob(clear, patterns, label + ":gzip", depth + 1)


def requirements(model):
    entries = [
        ("R01", "1", "Tema e y alcance", "Informe y modelos", "PREPARADO"),
        (
            "R02",
            "2",
            "Investigación detallada con mapas e imágenes",
            "Informe y 02_Modelos",
            "PREPARADO",
        ),
        (
            "R03",
            "2",
            "Justificación del almacenamiento Oracle",
            "Informe Asignación de información",
            "PREPARADO",
        ),
        (
            "R04",
            "2",
            "Justificación del almacenamiento MongoDB",
            "Informe Asignación de información",
            "PREPARADO",
        ),
        (
            "R05",
            "2 y 3",
            "ER tablas campos claves y condiciones",
            "02_Modelos y 03_Scripts_bases/oracle",
            "PREPARADO",
        ),
        (
            "R06",
            "3",
            "Seguridad Oracle",
            "Permisos sin claves y evidencias de denegación",
            "VERIFICADO",
        ),
        (
            "R07",
            "3",
            "Modelo documental campos índices y seguridad",
            "02_Modelos y 03_Scripts_bases/mongodb",
            "VERIFICADO",
        ),
        (
            "R08",
            "3",
            "Implementación en Oracle y MongoDB",
            "05_Exportaciones y aplicación",
            "VERIFICADO",
        ),
        (
            "R09",
            "3",
            "Al menos 30 registros por entidad",
            "60 por entidad de negocio; auxiliares explicados por función",
            "NEGOCIO_VERIFICADO_AUXILIARES_JUSTIFICADOS",
        ),
        (
            "R10",
            "3",
            "Exportar ambas bases",
            "05_Exportaciones/oracle/telecom.dmp y mongodb/telecom.archive.gz",
            "RESTAURACION_VERIFICADA",
        ),
        (
            "R11",
            "3",
            "Conectar y ejecutar CRUD en ambos motores",
            "Scripts 09_demo_crud y ensayo actual",
            "VERIFICADO",
        ),
        (
            "R12",
            "3",
            "Mostrar configuración de seguridad",
            "Permisos sin claves y pruebas de lectura/escritura",
            "VERIFICADO",
        ),
        (
            "R13",
            "3",
            "Interfaz CRUD en lenguaje elegido",
            "04_Aplicacion y capturas actuales",
            "VERIFICADO",
        ),
        (
            "R14",
            "3",
            "Seguimiento en las clases",
            "Guion con registro de seguimiento vacío",
            "PENDIENTE_EQUIPO_DOCENTE",
        ),
        (
            "R15",
            "3",
            "Exposición en semana 15",
            "Presentación y ensayo técnico preparados",
            "PENDIENTE_EXPOSICION_REAL",
        ),
        (
            "R16",
            "3",
            "Informe completo de implementación",
            "01_Informe_y_presentacion DOCX y PDF",
            "PREPARADO",
        ),
        (
            "R17",
            "3",
            "Presentación de exposición",
            "01_Informe_y_presentacion PPTX editable",
            "PREPARADO",
        ),
    ]
    report = "01_Informe_y_presentacion/Informe_implementacion.pdf"
    models = "02_Modelos/Modelos_y_mapas.pdf"
    rehearsal = "06_Evidencias/ensayo_actual"
    recovery = "06_Evidencias/correcciones_recuperacion/resultado.json"
    deck = (DOCUMENTS / "presentacion_final.txt").read_text().strip()
    paths = {
        "R01": [report, models],
        "R02": [report, "02_Modelos/01_contexto.svg", "02_Modelos/02_red.svg"],
        "R03": [report, "03_Scripts_bases/oracle/01_esquema.sql"],
        "R04": [report, "03_Scripts_bases/mongodb/01_colecciones.js"],
        "R05": [models, "05_Exportaciones/oracle/esquema_y_indices.sql"],
        "R06": ["05_Exportaciones/metadatos/seguridad_sin_claves.json", recovery],
        "R07": [models, "05_Exportaciones/metadatos/mongodb.json"],
        "R08": ["05_Exportaciones/manifiesto.json", rehearsal + "/navegador.json"],
        "R09": ["05_Exportaciones/manifiesto.json", report],
        "R10": [
            "05_Exportaciones/oracle/telecom.dmp",
            "05_Exportaciones/mongodb/telecom.archive.gz",
            "05_Exportaciones/verificacion/restauracion.json",
        ],
        "R11": [
            "03_Scripts_bases/oracle/09_demo_crud.sql",
            "03_Scripts_bases/mongodb/09_demo_crud.js",
            rehearsal + "/navegador.json",
        ],
        "R12": [
            "05_Exportaciones/metadatos/seguridad_sin_claves.json",
            rehearsal + "/ensayo_navegador.json",
            recovery,
        ],
        "R13": ["04_Aplicacion/web/src/App.tsx", rehearsal + "/04-ficha-cliente-detalle.png"],
        "R14": ["07_Guias/GUION_SUSTENTACION.md"],
        "R15": ["01_Informe_y_presentacion/" + deck, "07_Guias/GUION_SUSTENTACION.md"],
        "R16": [report, "01_Informe_y_presentacion/Informe_implementacion.docx"],
        "R17": ["01_Informe_y_presentacion/" + deck],
    }
    return {
        "pdf": model["source_pdf"],
        "criterio_auxiliares": "No se inventan usuarios ni eventos para inflar tablas auxiliares; explicar esta interpretación al docente.",
        "requisitos": [
            dict(
                zip(("id", "pagina_pdf", "requisito", "evidencia", "estado"), row),
                archivos=paths[row[0]],
            )
            for row in entries
        ],
        "nota_obtenida": None,
        "seguimiento_acreditado": False,
        "exposicion_acreditada": False,
        "portada_pendiente": TEAM["pending"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--preflight", action="store_true", help="Conservar una edición previa de comprobación."
    )
    args = parser.parse_args()
    bundle = BUNDLE.with_name(BUNDLE.name + "_preflight") if args.preflight else BUNDLE
    model = json.loads((ROOT / "scripts/entrega/datos_modelo.json").read_text(encoding="utf-8"))
    pdf = DOCUMENTS / "Informe_implementacion.pdf"
    if not pdf.is_file():
        raise RuntimeError("Falta el PDF verificado.")
    reader = PdfReader(pdf)
    content = "\n".join(page.extract_text() for page in reader.pages)
    for token in ("900", "TELECOM_AUTH_OWNER", "2016,76", "scrypt"):
        if token not in content:
            raise RuntimeError("El informe no corresponde a la versión vigente.")
    for stale in (
        "sesiones en memoria",
        "ambas acceden a las mismas bases",
        "No se realizaron pruebas de carga",
    ):
        if stale in content:
            raise RuntimeError("El informe conserva una afirmación obsoleta.")
    patterns = privacy_patterns()
    bundle.mkdir(exist_ok=False)
    deck_name = (DOCUMENTS / "presentacion_final.txt").read_text().strip()
    for name in (
        "Informe_implementacion.docx",
        "Informe_implementacion.pdf",
        deck_name,
    ):
        copy(DOCUMENTS / name, bundle / "01_Informe_y_presentacion" / name)
    copy(DOCUMENTS / "Modelos_y_mapas.pdf", bundle / "02_Modelos/Modelos_y_mapas.pdf")
    for file in (DOCUMENTS / "diagramas").iterdir():
        copy(file, bundle / "02_Modelos" / file.name)
    for file in (ROOT / "diagramas").glob("*.mmd"):
        copy(file, bundle / "02_Modelos/Fuentes_Mermaid" / file.name)
    for engine in ("oracle", "mongodb"):
        for file in (ROOT / engine).iterdir():
            if file.is_file():
                copy(file, bundle / "03_Scripts_bases" / engine / file.name)
    copy(
        DOCUMENTS / "documentos_ejemplo.json",
        bundle / "03_Scripts_bases/documentos_ejemplo.json",
    )
    tracked = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        .decode()
        .strip("\0")
        .split("\0")
    )
    source_base = bundle / "04_Aplicacion"
    for name in tracked:
        parts = Path(name).parts
        if parts[0] in (
            ".agents",
            ".codex",
            "evidencias",
            "exportaciones",
            "configuracion_privada",
            "output",
            "tmp",
        ):
            continue
        if name.endswith(".md") and len(parts) == 1 and name not in CURRENT_GUIDES:
            copy(ROOT / name, bundle / "07_Guias/Historial_documental" / name)
            continue
        copy(ROOT / name, source_base / name)
    for file in (ROOT / "web/dist").rglob("*"):
        if file.is_file():
            copy(file, source_base / file.relative_to(ROOT))
    # Evidencias mínimas requeridas por las pantallas y por la comparación del escritorio.
    for rel in (
        "evidencias/correcciones_rendimiento/resultado.json",
        "evidencias/correcciones_fase01/resumen.json",
    ):
        copy(ROOT / rel, source_base / rel)
    point = json.loads(
        (ROOT / "evidencias/correcciones_fase01/resumen.json").read_text(encoding="utf-8")
    )
    reference = ROOT / "referencias/escritorio_original"
    portable = (reference / "SHA256.json").is_file()
    baseline = json.loads(
        (
            reference / "SHA256.json" if portable else ROOT / "evidencias/desktop_antes_web.json"
        ).read_text(encoding="utf-8-sig")
    )
    (source_base / "evidencias/desktop_antes_web.json").write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    original = ROOT / point["codigo_inicial"] / "codigo.zip"
    comparison = source_base / point["codigo_inicial"] / "codigo.zip"
    comparison.parent.mkdir(parents=True, exist_ok=True)
    with (
        zipfile.ZipFile(comparison, "w", compression=zipfile.ZIP_DEFLATED) as archive,
    ):
        old = None if portable else zipfile.ZipFile(original)
        try:
            for name, expected in baseline.items():
                normalized = name.replace("\\", "/")
                source = (reference / "codigo" / normalized).resolve()
                if portable and not source.is_relative_to((reference / "codigo").resolve()):
                    raise RuntimeError("Referencia fuera del escritorio original.")
                data = source.read_bytes() if portable else old.read(normalized)
                if sha(data) != expected:
                    raise RuntimeError("La referencia de escritorio no coincide.")
                archive.writestr(normalized, data)
        finally:
            if old:
                old.close()
    backup = (ROOT / model["backup_path"]).resolve()
    if not backup.is_relative_to(ROOT / "exportaciones"):
        raise RuntimeError("Exportación fuera del proyecto.")
    from scripts.respaldos import verify_files

    verify_files(backup)
    manifest = json.loads((backup / "manifiesto.json").read_text(encoding="utf-8"))
    if (
        manifest["estado"] != "RESTAURACION_VERIFICADA"
        or manifest["filas_negocio_oracle"] != 540
        or manifest["documentos_negocio_mongo"] != 360
    ):
        raise RuntimeError("Exportación académica no vigente.")
    for file in backup.rglob("*"):
        if file.is_file():
            copy(file, bundle / "05_Exportaciones" / file.relative_to(backup))
    selected = (
        "evidencias/correcciones_rendimiento/",
        "evidencias/correcciones_recuperacion/",
        "evidencias/correcciones_integridad/",
        "evidencias/correcciones_identidad/",
    )
    for name in tracked:
        if name.startswith(selected):
            copy(
                ROOT / name,
                bundle / "06_Evidencias" / Path(name).relative_to("evidencias"),
            )
    rehearsal = ROOT / model["rehearsal_evidence"]
    for file in rehearsal.iterdir():
        if file.suffix == ".png" or file.name in (
            "resultado.json",
            "navegador.json",
            "ensayo_navegador.json",
        ):
            copy(file, bundle / "06_Evidencias/ensayo_actual" / file.name)
    latest_cut = (ROOT / "evidencias/entrega_final/ultimo_corte.txt").read_text().strip()
    copy(
        ROOT / latest_cut / "corte_academico.json",
        bundle / "06_Evidencias/corte_academico.json",
    )
    copy(
        ROOT / "evidencias/incorporacion_fabrizio/documentos.json",
        bundle / "06_Evidencias/documentos.json",
    )
    if not args.preflight:
        copy(
            ROOT / "evidencias/entrega_final/comprobacion_preflight.json",
            bundle / "06_Evidencias/comprobacion_preflight.json",
        )
    for evidence_folder in ("cierre_h08_h13", "incorporacion_fabrizio"):
        for file in (ROOT / "evidencias" / evidence_folder).iterdir():
            if (
                file.is_file()
                and file.suffix in (".json", ".png")
                and file.name not in ("paquete.json",)
            ):
                copy(file, bundle / "06_Evidencias" / evidence_folder / file.name)
    for name in CURRENT_GUIDES:
        copy(ROOT / name, bundle / "07_Guias" / name)
    copy(ROOT / "ENTREGA_ACADEMICA.md", bundle / "LEEME.md")
    copy(DOCUMENTS / "fuentes.json", bundle / "07_Guias/fuentes.json")
    matrix = requirements(model)
    (bundle / "07_Guias/MATRIZ_REQUISITOS.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paragraphs = [
        "# Matriz de requisitos del enunciado",
        "",
        "Documento fuente: " + model["source_pdf"]["name"],
        "SHA256: " + model["source_pdf"]["sha256"],
        "",
        matrix["criterio_auxiliares"],
        "",
    ]
    for row in matrix["requisitos"]:
        paragraphs.extend(
            [
                "**" + row["id"] + " " + row["requisito"] + "**",
                "",
                "Página "
                + row["pagina_pdf"]
                + ". Estado: "
                + row["estado"]
                + ". Evidencia: "
                + row["evidencia"]
                + ".",
                "Archivos: " + "; ".join(row["archivos"]),
                "",
            ]
        )
    (bundle / "07_Guias/MATRIZ_REQUISITOS.md").write_text("\n".join(paragraphs), encoding="utf-8")
    (bundle / "07_Guias/Historial_documental/LEEME.md").write_text(
        "# Documentación histórica\n\nEstos archivos describen etapas previas y conservan sus fechas y resultados. Para el estado actual usar LEEME.md, el informe y las guías vigentes del nivel superior. Sus conteos y pendientes iniciales no describen la entrega actual.\n",
        encoding="utf-8",
    )
    for row in matrix["requisitos"]:
        for rel in row["archivos"]:
            resolved = (bundle / rel).resolve()
            if not resolved.is_relative_to(bundle.resolve()) or not resolved.is_file():
                raise RuntimeError("Referencia de requisito ausente: " + row["id"] + " / " + rel)
    files = {}
    for file in sorted(bundle.rglob("*")):
        if not file.is_file():
            continue
        rel = file.relative_to(bundle).as_posix()
        if re.search(
            r"(^|/)(credentials[^/]*\.xml|.*\.dpapi\.xml|.*\.(key|pem|pfx|p12)|\.env)$",
            rel,
            re.I,
        ):
            raise RuntimeError("Archivo privado no permitido: " + rel)
        data = file.read_bytes()
        inspect_blob(data, patterns, rel)
        files[rel] = {"bytes": len(data), "sha256": sha(data)}
    release = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "edition": EDITION,
        "git_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
        "source_files": {
            name: sha((source_base / name).read_bytes())
            for name in tracked
            if (source_base / name).is_file()
        },
        "academic_identity": {
            "members": TEAM["members"],
            "pending": matrix["portada_pendiente"],
        },
        "report_pages": len(reader.pages),
        "slides": 16,
        "business_records": 900,
        "private_operational_backup_included": False,
        "active_passwords_or_verifiers_found": False,
        "native_exports_verified": True,
        "rehearsal": "AUTOMATIZADO_AISLADO_VERIFICADO",
        "team_rehearsal_or_attendance_accredited": False,
        "files": files,
    }
    (bundle / "MANIFIESTO_ENTREGA.json").write_text(
        json.dumps(release, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    archive = OUT / (
        "Entrega_BD2_Telecom_" + EDITION + ("_preflight" if args.preflight else "") + ".zip"
    )
    if archive.exists():
        raise RuntimeError("El ZIP de esta edición ya existe; conservar la revisión anterior.")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
        for file in sorted(bundle.rglob("*")):
            if file.is_file():
                zipped.write(file, file.relative_to(bundle).as_posix())
    with zipfile.ZipFile(archive) as zipped:
        if zipped.testzip() is not None:
            raise RuntimeError("CRC incorrecto.")
        for name, record in files.items():
            if sha(zipped.read(name)) != record["sha256"]:
                raise RuntimeError("Hash incorrecto en " + name)
    digest = sha(archive.read_bytes())
    archive.with_suffix(".zip.sha256.txt").write_text(
        digest + "  " + archive.name + "\n", encoding="ascii"
    )
    result = {
        "status": "VERIFICADO",
        "archive": str(archive.relative_to(ROOT)),
        "sha256": digest,
        "files": len(files),
        "report_pages": len(reader.pages),
        "slides": 16,
        "private_material_matches": 0,
        "source_git_base": release["git_base"],
        "requirements": len(matrix["requisitos"]),
    }
    (
        ROOT
        / (
            "evidencias/incorporacion_fabrizio/paquete_preflight.json"
            if args.preflight
            else "evidencias/incorporacion_fabrizio/paquete.json"
        )
    ).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
