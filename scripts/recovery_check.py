"""Ensayo HTTP sobre el código y destinos recuperados; sin credenciales administrativas."""

import json
import os
import re
import secrets
import socket
import sys
import threading
import time

import httpx
import oracledb
import uvicorn
from pymongo import MongoClient
from pymongo.errors import OperationFailure

STAGE = "guardas"
LAST_HTTP = None


def check():
    global STAGE
    tag = os.environ["TELECOM_RECOVERY_TAG"]
    if not re.fullmatch("[a-f0-9]{12}", tag):
        raise ValueError("Identificador de recuperación inválido.")
    prefix = "BD2_R_" + tag.upper()
    configs = json.loads(os.environ["WEB_DB_CONFIG"])
    auth = json.loads(os.environ["WEB_AUTH_CONFIG"])
    if (
        os.environ["TELECOM_ORACLE_SCHEMA"] != prefix + "_B"
        or os.environ["TELECOM_AUTH_SCHEMA"] != prefix + "_I"
        or auth["user"] != prefix + "_A"
    ):
        raise ValueError("La prueba exige destinos aislados de esta ejecución.")
    for role, suffix in (("operator", "O"), ("reader", "R")):
        c = configs[role]
        if (
            c["oracle_user"] != prefix + "_" + suffix
            or c["mongo_db"] != "telecom_recovery_" + tag
            or c["mongo_auth_source"] != c["mongo_db"]
        ):
            raise ValueError("Configuración fuera del destino aislado.")
    STAGE = "permisos_motores"
    denied = 0
    for role, c in configs.items():
        with (
            oracledb.connect(
                user=c["oracle_user"],
                password=c["oracle_password"],
                dsn=c["oracle_dsn"],
            ) as conn,
            conn.cursor() as cur,
        ):
            statements = [
                "SELECT id_cliente FROM TELECOM_OWNER.CLIENTE WHERE 1=0",
                "SELECT username FROM TELECOM_AUTH_OWNER.AUTH_USERS WHERE 1=0",
                f"DELETE FROM {prefix}_B.AUDITORIA_WEB WHERE 1=0",
            ]
            if role == "reader":
                statements.append(f"UPDATE {prefix}_B.CLIENTE SET estado='ACTIVO' WHERE 1=0")
            for sql in statements:
                try:
                    cur.execute(sql)
                except oracledb.DatabaseError as exc:
                    if exc.args[0].code not in (942, 1031, 41900):
                        raise
                    denied += 1
                else:
                    raise RuntimeError("Se permitió una operación prohibida.")
        with MongoClient(
            c["mongo_host"],
            int(c["mongo_port"]),
            username=c["mongo_user"],
            password=c["mongo_password"],
            authSource=c["mongo_auth_source"],
            serverSelectionTimeoutMS=5000,
        ) as client:
            for db, operation in (
                ("telecom_operaciones", "read"),
                (c["mongo_db"], "audit"),
            ):
                try:
                    if operation == "read":
                        client[db].logs_tecnicos.find_one()
                    else:
                        client[db].auditoria_web.delete_many({"_id": "recuperacion_no_existe"})
                except OperationFailure as exc:
                    if exc.code != 13:
                        raise
                    denied += 1
                else:
                    raise RuntimeError("MongoDB permitió una operación prohibida.")
    with oracledb.connect(**auth) as conn, conn.cursor() as cur:
        for table in ("AUTH_SESSIONS", "AUTH_ATTEMPTS", "AUTH_JOBS"):
            cur.execute(f"SELECT COUNT(*) FROM {prefix}_I.{table}")
            if cur.fetchone()[0]:
                raise RuntimeError("Se conservaron credenciales de sesión o leases previos.")
        for table in ("AUTH_USERS", "AUTH_EVENTS", "AUTH_RUNS"):
            try:
                cur.execute(f"DELETE FROM {prefix}_I.{table} WHERE 1=0")
            except oracledb.DatabaseError as exc:
                if exc.args[0].code not in (942, 1031, 41900):
                    raise
                denied += 1
            else:
                raise RuntimeError("La cuenta de identidad puede borrar evidencia.")
    STAGE = "arranque"
    from web_api.server import create_app

    synthetic = {
        "recuperacion.operador": {
            "password": "Prueba-" + secrets.token_hex(20),
            "role": "operator",
            "display": "Prueba de recuperación",
        },
        "recuperacion.lector": {
            "password": "Prueba-" + secrets.token_hex(20),
            "role": "reader",
            "display": "Prueba de consulta",
        },
    }
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    os.environ["TELECOM_WEB_PORT"] = str(port)
    app = create_app(login_config=synthetic)
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
    )
    thread = threading.Thread(target=server.run)
    thread.start()
    headers = {"Origin": f"http://127.0.0.1:{port}"}
    base = headers["Origin"]
    requests = 0

    def request(client, method, url, code=200, **kw):
        nonlocal requests
        global LAST_HTTP
        response = client.request(method, "/api" + url, **kw)
        requests += 1
        LAST_HTTP = {
            "method": method,
            "path": url,
            "actual": response.status_code,
            "expected": code,
        }
        if response.status_code != code:
            raise RuntimeError("HTTP inesperado en " + url + ": " + str(response.status_code))
        return response

    try:
        for _ in range(150):
            if server.started:
                break
            if not thread.is_alive():
                raise RuntimeError("No inició la aplicación recuperada.")
            time.sleep(0.1)
        else:
            raise RuntimeError("Tiempo de arranque agotado.")
        with (
            httpx.Client(base_url=base, headers=headers, timeout=30, trust_env=False) as op,
            httpx.Client(base_url=base, headers=headers, timeout=30, trust_env=False) as reader,
        ):
            page = op.get("/")
            if page.status_code != 200 or "<html" not in page.text:
                raise RuntimeError("No se recuperó la interfaz compilada.")
            STAGE = "autenticacion"
            request(op, "GET", "/auth/me", 401)
            op.cookies.set("telecom_session", os.environ["TELECOM_REVOKED_TEST_COOKIE"])
            request(op, "GET", "/auth/me", 401)
            op.cookies.clear()
            status = request(op, "GET", "/ready").json()
            if status["status"] != "ready" or not all(
                r["ok"] for r in status["dependencies"].values()
            ):
                raise RuntimeError("La copia no está disponible.")
            for client, name in (
                (op, "recuperacion.operador"),
                (reader, "recuperacion.lector"),
            ):
                value = request(
                    client,
                    "POST",
                    "/auth/login",
                    json={"username": name, "password": synthetic[name]["password"]},
                ).json()
                client.headers["x-csrf-token"] = value["csrf"]
                request(client, "GET", "/auth/me")
            STAGE = "consultas"
            request(op, "GET", "/dashboard")
            for entity in ("CLIENTE", "logs_tecnicos"):
                value = request(reader, "GET", "/entities/" + entity).json()
                if value["total"] < 1:
                    raise RuntimeError("No se recuperó el listado.")
            lines = request(op, "GET", "/entities/LINEA").json()["rows"]
            request(op, "GET", "/lines/" + str(lines[0]["id_linea"]) + "/dossier")
            STAGE = "crud_concurrencia_auditoria"
            for entity, values, field in (
                (
                    "CLIENTE",
                    {
                        "tipo_documento": "DNI",
                        "numero_documento": "89" + str(secrets.randbelow(1000000)).zfill(6),
                        "nombre": "Prueba de recuperación",
                        "fecha_registro": "2026-11-09T12:00:00Z",
                        "estado": "ACTIVO",
                    },
                    "nombre",
                ),
                (
                    "logs_tecnicos",
                    {
                        "id_equipo": 1,
                        "fecha": "2026-11-09T12:00:00Z",
                        "nivel": "INFO",
                        "componente": "recuperacion",
                        "mensaje": "Prueba de recuperación",
                        "contexto": {"prueba": tag},
                    },
                    "mensaje",
                ),
            ):
                request(reader, "POST", "/entities/" + entity, 403, json={"values": values})
                key = request(
                    op, "POST", "/entities/" + entity, 201, json={"values": values}
                ).json()["id"]
                url = f"/entities/{entity}/{key}"
                row = request(op, "GET", url).json()
                request(
                    op,
                    "PUT",
                    url,
                    json={"values": {**values, field: "Recuperación verificada"}},
                    headers={"If-Match": row["_version"]},
                )
                request(
                    op,
                    "PUT",
                    url,
                    409,
                    json={"values": values},
                    headers={"If-Match": row["_version"]},
                )
                row = request(op, "GET", url).json()
                if row[field] != "Recuperación verificada":
                    raise RuntimeError("Se perdió el control de versión.")
                request(op, "DELETE", url, headers={"If-Match": row["_version"]})
            request(op, "GET", "/audit")
            STAGE = "sesion_persistente"
            cookies = dict(op.cookies)
            from web_api.identity import Store

            reopened = Store(auth)
            try:
                if (
                    reopened.session(cookies["telecom_session"])["username"]
                    != "recuperacion.operador"
                ):
                    raise RuntimeError("La sesión no persistió al reabrir el almacén.")
            finally:
                reopened.close()
            return {
                "http_requests": requests,
                "readiness_dependencies": len(status["dependencies"]),
                "database_denials": denied,
                "crud_both_engines": True,
                "reader_write_rejected": True,
                "optimistic_conflicts_rejected": True,
                "persistent_session_reopened": True,
                "source_access_rejected": True,
                "previous_sessions_absent": True,
                "synthetic_replay_cookie_rejected": True,
                "synthetic_accounts_only": True,
                "served_from_recovered_code": True,
            }
    finally:
        server.should_exit = True
        thread.join(30)
        if thread.is_alive():
            raise RuntimeError("No cerró la aplicación recuperada.")


if __name__ == "__main__":
    try:
        print(json.dumps(check()))
    except Exception as exc:
        print(
            json.dumps(
                {
                    "status": "FALLIDO",
                    "stage": STAGE,
                    "error_type": type(exc).__name__,
                    "last_http": LAST_HTTP,
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(1) from None
