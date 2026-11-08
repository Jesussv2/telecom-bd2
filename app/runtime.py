"""Rutas del equipo; no dependen de la ubicación del repositorio ni del usuario original."""

import os
from pathlib import Path


def runtime_root():
    return Path(os.environ.get("TELECOM_RUNTIME_ROOT", str(Path.home() / "BD2-Tools"))).resolve()


def font_directory():
    return Path(
        os.environ.get(
            "TELECOM_FONT_DIR", str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "Fonts")
        )
    ).resolve()


def font_files():
    folder = font_directory()
    regular, bold = folder / "arial.ttf", folder / "arialbd.ttf"
    if regular.is_file() and bold.is_file():
        return regular, bold
    import reportlab

    bundled = Path(reportlab.__file__).resolve().parent / "fonts"
    regular, bold = bundled / "Vera.ttf", bundled / "VeraBd.ttf"
    if not regular.is_file() or not bold.is_file():
        raise RuntimeError("Faltan las fuentes del generador PDF.")
    return regular, bold
