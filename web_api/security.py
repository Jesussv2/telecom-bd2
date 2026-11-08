"""Autorización y validación de los límites HTTP."""

import hmac
import re
from types import SimpleNamespace
from fastapi import Request, HTTPException, Depends
from app.metadata import fields
from scripts.modelo_telecom import TABLES, COLLECTIONS
from web_api import changes, geography

COOKIE = "telecom_session"


def dependencies(state, services):
    def precondition(request):
        value = request.headers.get("if-match", "").strip().strip('"')
        if not value:
            raise changes.VersionRequired(
                "Falta la versión del registro. Actualiza el listado y vuelve a abrirlo."
            )
        if not re.fullmatch("[0-9a-f]{64}", value):
            raise HTTPException(422, "La versión del registro no es válida.")
        return value

    def session(request: Request):
        token = request.cookies.get(COOKIE, "")
        entry = state.session(token)
        if request.method not in ("GET", "HEAD") and not hmac.compare_digest(
            request.headers.get("x-csrf-token", "").encode(), entry["csrf"].encode()
        ):
            raise HTTPException(403, "Token de seguridad inválido. Actualiza la página.")
        if entry["must_change"] and request.url.path not in (
            "/api/auth/me",
            "/api/auth/password",
            "/api/auth/logout",
        ):
            raise HTTPException(403, "Cambia tu contraseña inicial para continuar.")
        return entry

    def administrator(entry=Depends(session)):
        if not entry["admin"]:
            raise HTTPException(403, "Esta acción requiere una cuenta administradora.")
        return entry

    def service(entry=Depends(session)):
        return services[entry["role"]]

    def writer(entry=Depends(session)):
        if entry["role"] != "operator":
            raise HTTPException(403, "Tu cuenta tiene permisos de consulta.")
        return services["operator"]

    def entity(name):
        if name not in TABLES and name not in COLLECTIONS:
            raise HTTPException(404, "Módulo no encontrado.")

    def values(name, data):
        entity(name)
        unknown = (
            set(data)
            - set(fields(name))
            - (set(geography.VIRTUAL) if name == "ESTACION_BASE" else set())
        )
        if unknown:
            raise HTTPException(422, "El formulario contiene campos no permitidos.")
        return data

    return SimpleNamespace(
        session=session,
        administrator=administrator,
        service=service,
        writer=writer,
        entity=entity,
        values=values,
        precondition=precondition,
    )
