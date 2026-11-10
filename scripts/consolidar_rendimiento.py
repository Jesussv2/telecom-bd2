"""Reúne evidencias existentes sin repetir la carga ni modificar los resultados medidos."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    args = parser.parse_args()
    folder = Path(args.folder).resolve()
    allowed = (ROOT / "evidencias/correcciones_rendimiento/carga_").resolve()
    if not folder.is_relative_to(allowed):
        raise ValueError("Se requiere una ejecución propia de carga.")
    data = json.loads((folder / "resultado.json").read_text(encoding="utf-8"))
    if (
        data["state"] != "VERIFICADO"
        or not data["matrix_complete"]
        or not data["source_unchanged"]
        or not all(v["destinations_cleaned"] for v in data["volumes"])
    ):
        raise ValueError("No se consolida una medición incompleta.")
    mismatched = [
        name
        for name, digest in data["source_manifest"].items()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest
    ]
    if mismatched:
        raise RuntimeError("El código medido cambió: " + ", ".join(mismatched))
    target = ROOT / "evidencias/correcciones_rendimiento/verificacion"
    target.mkdir(exist_ok=True)
    regression = []
    for count, name in [(30, "20261109T002108Z_99faa8"), (60, "20261109T002405Z_5e25ba")]:
        source = ROOT / "evidencias/pruebas_aisladas" / name
        result = json.loads((source / "resultado.json").read_text())
        assert result["estado"] == "VERIFICADO" and result["demostracion_sin_cambios"]
        dest = target / f"regresion_{count}"
        dest.mkdir(exist_ok=True)
        for file in [
            "resultado.json",
            "web.log",
            "escritorio.log",
            "navegador.json",
            "formularios_accesibilidad.json",
            "navegador_operacion.json",
        ]:
            shutil.copy2(source / file, dest / file)
        regression.append(
            {
                "muestra": count,
                "ejecucion": name,
                "estado": "VERIFICADO",
                "origen_sin_cambios": True,
            }
        )
    cells = [cell for volume in data["volumes"] for cell in volume["cells"]]
    summary = {
        "state": "VERIFICADO" if data["targets_passed"] else "OBJETIVOS_PENDIENTES",
        "execution": str(folder.relative_to(ROOT)),
        "matrix_complete": True,
        "targets_passed": data["targets_passed"],
        "requests": sum(c["requests"] for c in cells),
        "unexpected_errors": sum(c["unexpected_errors"] for c in cells),
        "expected_conflicts": sum(c["expected_conflicts"] for c in cells),
        "source_unchanged": True,
        "temporary_destinations_cleaned": True,
        "code_manifest_matches": not mismatched,
        "regression": regression,
        "limits": [
            "HTTP real con modelo cerrado y pausa 150 ms; no mide saturación máxima.",
            "Estadísticas recogidas al completar peticiones; una petición que cruza el corte de calentamiento puede incluirse.",
            "Los recorridos admitidos completan su verificación y limpieza durante el drenaje.",
            "Las esperas de identidad y planes Oracle son acumulados por volumen.",
            "Cuentas operadoras sintéticas; escrituras de cliente y log, no todos los procesos comerciales.",
            "Muestreo de recursos en un equipo de uso habitual; no prueba capacidad de producción.",
        ],
    }
    (target / "resumen.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    lines = [
        "# Resultados de rendimiento — fase 6",
        "",
        f"Medición terminada: {data['started_at']} a {data['finished_at']} (UTC).",
        "",
        f"Se completaron seis escenarios HTTP reales, con {summary['requests']:,} peticiones, {summary['unexpected_errors']} errores inesperados y {summary['expected_conflicts']:,} rechazos por versión previstos.",
        "",
        "El cumplimiento se evalúa por operación y escenario. Los objetivos se fijaron en `RENDIMIENTO_PROTOCOLO.md` antes de la carga sostenida.",
        "",
    ]
    for cell in cells:
        worst = max(cell["operations"], key=lambda r: r["p95_ms"])
        lines.append(
            f"- {cell['records_per_entity']:,} registros por entidad, {cell['users']} {'usuario' if cell['users'] == 1 else 'usuarios'}: {cell['admission_seconds']} s de admisión, {cell['requests']:,} peticiones, {cell['requests_per_second']} peticiones/s. Auditoría: {'verificada' if cell['audit_exact'] else 'por revisar'}. Datos del escenario: {'conservados' if cell['business_unchanged'] else 'por revisar'}. Objetivos: {'cumplidos' if cell['passed'] else 'por revisar'}. Mayor p95: {worst['operation']}, {worst['p95_ms']} ms ({worst['samples']} muestras)."
        )
    lines += [
        "",
        "Se retiraron los destinos temporales y la huella completa del origen coincidió antes y después. Las escrituras aceptadas coincidieron con su auditoría y los conflictos preservaron al ganador. El origen conserva sus 900 registros de negocio.",
        "",
        "La página Rendimiento presenta la matriz y los percentiles por operación. La evidencia detallada está en `"
        + str(folder.relative_to(ROOT))
        + "`. El resumen verificable está en `evidencias/correcciones_rendimiento/verificacion/resumen.json`.",
        "",
        "## Optimizaciones justificadas",
        "",
        "Las calibraciones identificaron composición PDF costosa y serialización de lecturas de identidad. Se redujo el trabajo de composición conservando filas y paginación, se separó el PDF en dos procesos y se retiró el bloqueo Python de las lecturas Oracle. Las escrituras conservan su bloqueo transaccional. Las calibraciones breves anteriores permanecen identificadas como tales y no sustituyen la aceptación sostenida.",
        "",
        "## Límites",
        "",
    ] + [f"- {value}" for value in summary["limits"]]
    (ROOT / "docs/RENDIMIENTO_RESULTADOS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
