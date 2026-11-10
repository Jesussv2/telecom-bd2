"""Comprueba accesos HTTP locales sin cambiar la clave elegida por una persona."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import httpx
from scripts import respaldos as native
from scripts.fingerprints import source_snapshot
from web_api.identity import Store


def business(snapshot):
    return {
        key: value for key, value in snapshot.items() if not key.startswith("TELECOM_AUTH_OWNER.")
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    path = (
        args.output
        or root
        / "evidencias/correcciones_identidad"
        / ("accesos_http_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    ).resolve()
    if not path.is_relative_to(root / "evidencias") or path.exists():
        raise ValueError(
            "Usa un archivo nuevo dentro de evidencias para conservar los certificados anteriores."
        )
    config = json.loads(os.environ["WEB_LOGIN_CONFIG"])
    state = Store(json.loads(os.environ["WEB_AUTH_CONFIG"]))
    try:
        accounts = {user["username"]: user for user in state.users()}
    finally:
        state.close()
    rows = []
    origin = {"origin": "http://127.0.0.1:8770"}
    with native.oracle(admin=True) as admin, native.mongo() as mongo:
        before = business(source_snapshot(admin, mongo))
        for name in sorted(accounts):
            user = accounts[name]
            if name not in config:
                rows.append({**user, "estado": "CLAVE_GESTIONADA_POR_TITULAR_NO_SE_PRUEBA"})
                continue
            if (
                user["active"]
                and name in ("jesus.cordova", "lucia.demo")
                and not user["must_change"]
            ):
                rows.append(
                    {
                        "username": name,
                        "estado": "CLAVE_PERSONAL_YA_ELEGIDA_NO_SE_PRUEBA_LA_INICIAL",
                    }
                )
                continue
            with httpx.Client(base_url="http://127.0.0.1:8770", timeout=15) as client:
                response = client.post(
                    "/api/auth/login",
                    headers=origin,
                    json={"username": name, "password": config[name]["password"]},
                )
                if not user["active"]:
                    if response.status_code != 401 or client.get("/api/auth/me").status_code != 401:
                        raise RuntimeError("Una cuenta desactivada conserva acceso HTTP.")
                    rows.append(
                        {**user, "estado": "DESACTIVADA_SIN_ACCESO", "login": 401, "sesion": 401}
                    )
                    continue
                if response.status_code != 200:
                    raise RuntimeError("Un acceso inicial local no pudo verificarse.")
                session = response.json()
                if any(
                    session[key] != user[key]
                    for key in ("username", "role", "admin", "must_change")
                ):
                    raise RuntimeError("Los permisos recibidos no coinciden.")
                meta = client.get("/api/meta").status_code
                if meta != (403 if user["must_change"] else 200):
                    raise RuntimeError("El cambio inicial obligatorio no se aplica.")
                headers = dict(origin, **{"x-csrf-token": session["csrf"]})
                if (
                    client.post("/api/auth/logout", headers=headers).status_code != 200
                    or client.get("/api/auth/me").status_code != 401
                ):
                    raise RuntimeError("El cierre de sesión no se confirmó.")
                rows.append({**user, "login": 200, "meta": meta, "sesion_revocada_al_salir": True})
        after = business(source_snapshot(admin, mongo))
        if before != after:
            raise RuntimeError("Cambió el contenido comercial durante la comprobación.")
        with admin.cursor() as cur:
            cur.execute(
                "SELECT password_algorithm,password_params,COUNT(*) FROM TELECOM_AUTH_OWNER.AUTH_USERS GROUP BY password_algorithm,password_params"
            )
            profiles = [
                {"algoritmo": a, "parametros": json.loads(p), "cuentas": n}
                for a, p, n in cur.fetchall()
            ]
    report = {
        "estado": "VERIFICADO",
        "accesos": rows,
        "perfiles": profiles,
        "negocio_y_permisos_sin_cambios": before == after,
        "contrasenas_personales_elegidas_por_el_agente": False,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    print(
        json.dumps({"estado": report["estado"], "cuentas": len(rows), "negocio_sin_cambios": True})
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Comprobación local fallida: " + type(exc).__name__)
        raise SystemExit(1) from None
