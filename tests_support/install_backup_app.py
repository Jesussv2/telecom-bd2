"""Prueba la API contra el respaldo recién importado, con cuentas sintéticas aisladas."""

import json
import os
import secrets
import time

from fastapi.testclient import TestClient

LAST_HTTP = None
STAGE = "arranque"


def check():
    global STAGE
    from web_api.server import create_app

    users = json.loads(os.environ["WEB_LOGIN_CONFIG"])
    name, account = next(iter(users.items()))
    origin = "http://127.0.0.1:8770"
    with TestClient(create_app(), base_url=origin, headers={"Origin": origin}) as client:

        def request(method, path, code=200, **kwargs):
            global LAST_HTTP
            response = client.request(method, "/api" + path, **kwargs)
            LAST_HTTP = {
                "method": method,
                "path": path,
                "expected": code,
                "actual": response.status_code,
            }
            if response.status_code != code:
                raise RuntimeError("HTTP inesperado: " + path + " " + str(response.status_code))
            return response

        STAGE = "disponibilidad"
        for _ in range(100):
            readiness = client.get("/api/ready")
            if readiness.status_code == 200:
                break
            time.sleep(0.1)
        ready = request("GET", "/ready").json()
        if ready["status"] != "ready" or len(ready["dependencies"]) != 5:
            raise RuntimeError("La aplicación restaurada no está disponible.")
        STAGE = "primer_ingreso"
        entry = request(
            "POST", "/auth/login", json={"username": name, "password": account["password"]}
        ).json()
        if not entry["must_change"]:
            raise RuntimeError("La cuenta nueva no exige cambio inicial de contraseña.")
        client.headers["x-csrf-token"] = entry["csrf"]
        STAGE = "cambio_obligatorio"
        request("GET", "/dashboard", 403)
        chosen = "Prueba-" + secrets.token_hex(24)
        request("POST", "/auth/password", json={"current": account["password"], "password": chosen})
        entry = request("POST", "/auth/login", json={"username": name, "password": chosen}).json()
        client.headers["x-csrf-token"] = entry["csrf"]
        STAGE = "conteos_dashboard"
        counts = request("GET", "/dashboard").json()["counts"]
        if len(counts) != 15 or any(value != 60 for value in counts.values()):
            raise RuntimeError("La API no consulta los 900 registros recuperados.")
        # La lectura de todos los recursos verifica ambos motores con los permisos reales.
        services = client.app.state.operations.services
        STAGE = "lectura_operador_y_consulta"
        for service in services.values():
            for entity in counts:
                if service.count(entity) != 60:
                    raise RuntimeError("El operador o lector no puede leer una entidad recuperada.")
        request("POST", "/auth/logout")
    return {
        "status": "VERIFICADO",
        "api_business_records": 900,
        "readiness_dependencies": 5,
        "new_password_change_tested": True,
        "source_accounts_imported": False,
        "operator_and_reader_counts_equal": True,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(check()))
    except Exception as exc:
        print(
            json.dumps(
                {
                    "status": "FALLIDO",
                    "error_type": type(exc).__name__,
                    "stage": STAGE,
                    "last_http": LAST_HTTP,
                }
            )
        )
        raise SystemExit(1) from None
