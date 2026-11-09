"""Entrada del respaldo completo y del ensayo de recuperación aislada."""

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from scripts import respaldos as native
from scripts.recovery_capture import capture
from scripts.recovery_restore import restore


def failure_check(folder, evidence):
    """Provoca un error después de bloquear; no exporta ni modifica filas."""
    from unittest.mock import patch
    from scripts.fingerprints import source_snapshot
    from scripts.recovery_capture import permissions

    class PlannedFailure(Exception):
        pass

    with native.oracle(admin=True) as admin, native.mongo() as client:
        before = source_snapshot(admin, client)
        security = permissions(admin, client)
        try:
            with patch(
                "scripts.recovery_capture.native.datapump", side_effect=PlannedFailure
            ):
                capture(folder, evidence)
        except PlannedFailure:
            pass
        else:
            raise RuntimeError("No se produjo el fallo controlado esperado.")
        result = json.loads((evidence / "captura.json").read_text(encoding="utf-8"))
        if (
            result["status"] != "FALLIDO"
            or not result.get("mongo_unlocked")
            or not result.get("oracle_locks_released")
        ):
            raise RuntimeError("El fallo no liberó los bloqueos.")
        if (
            client.admin.command("currentOp").get("fsyncLock")
            or source_snapshot(admin, client) != before
            or permissions(admin, client) != security
        ):
            raise RuntimeError("El origen no quedó intacto después del fallo.")
        with admin.cursor() as cur:
            for owner, table in (
                ("TELECOM_OWNER", "CLIENTE"),
                ("TELECOM_AUTH_OWNER", "AUTH_USERS"),
            ):
                cur.execute(f"LOCK TABLE {owner}.{table} IN ROW EXCLUSIVE MODE NOWAIT")
            admin.rollback()
        native.write_json(
            evidence / "resultado.json",
            {
                "status": "FALLO_CONTROLADO_VERIFICADO",
                "source_unchanged": True,
                "locks_released": True,
                "no_package_certified": True,
            },
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--check-failure", action="store_true")
    args = parser.parse_args()
    if args.key_file and not args.restore:
        parser.error("--key-file requiere --restore")
    stamp = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex[:6]
    )
    evidence = native.ROOT / "evidencias/correcciones_recuperacion" / stamp
    evidence.mkdir(parents=True)
    folder = native.ROOT / "exportaciones/operativos_privados"
    folder.mkdir(parents=True, exist_ok=True)
    if args.check_failure:
        if args.restore or args.key_file:
            raise ValueError("El ensayo de fallo no acepta un paquete existente.")
        failure_check(folder, evidence)
        print(
            json.dumps(
                {"status": "FALLO_CONTROLADO_VERIFICADO", "evidencia": str(evidence)}
            )
        )
        return
    if args.restore:
        path = args.restore.resolve()
        if not path.is_relative_to(folder.resolve()) or path == folder.resolve():
            raise ValueError(
                "El respaldo debe estar en exportaciones/operativos_privados."
            )
        key = args.key_file
    else:
        path, key = capture(folder, evidence)
    result = restore(path, evidence, key)
    native.write_json(
        evidence / "resultado.json",
        {
            "status": result["status"],
            "package": str(path.relative_to(native.ROOT)),
            "capture_and_restore": not bool(args.restore),
            "evidence": str(evidence.relative_to(native.ROOT)),
            "source_unchanged": result["source_unchanged"],
            "destinations_removed": result["destinations_removed"],
        },
    )
    print(
        json.dumps(
            {
                "status": result["status"],
                "evidencia": str(evidence),
                "respaldo_privado": str(path),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("No se certificó la recuperación: " + type(exc).__name__, file=sys.stderr)
        raise SystemExit(1) from None
