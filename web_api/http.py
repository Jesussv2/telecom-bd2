"""API local autenticada sobre los servicios de negocio compartidos de app/."""

import os
import uuid
import oracledb
from bson.errors import InvalidId
from fastapi.responses import JSONResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.service import BusinessError, user_message
from web_api.validation import FormValidationError
from web_api import changes, identity


ORIGINS = {
    "http://127.0.0.1:8770",
    "http://localhost:8770",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
}


def configure_http(app, operations):
    port = int(os.environ.get("TELECOM_WEB_PORT", "8770"))
    extra_origins = {
        item.strip() for item in os.environ.get("WEB_EXTRA_ORIGINS", "").split(",") if item.strip()
    }
    origins = ORIGINS | {f"http://127.0.0.1:{port}", f"http://localhost:{port}"} | extra_origins
    extra_hosts = [
        item.strip() for item in os.environ.get("WEB_ALLOWED_HOSTS", "").split(",") if item.strip()
    ]

    @app.exception_handler(identity.IdentityError)
    async def identity_failure(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "testserver", *extra_hosts],
    )

    @app.middleware("http")
    async def headers(request, call_next):
        request.state.request_id = str(uuid.uuid4())
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and request.headers.get("origin") not in origins
        ):
            return JSONResponse({"detail": "Origen no permitido."}, status_code=403)
        try:
            response = await call_next(request)
        except Exception as exc:
            response = await failure(request, exc)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'"
        )
        if request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Exception)
    async def failure(request, exc):
        # Se evita devolver trazas, SQL o detalles de credenciales al navegador.
        if isinstance(exc, InvalidId):
            # Un identificador de MongoDB mal formado no puede existir: es un 404, no una caída.
            return JSONResponse({"detail": "El registro no existe."}, status_code=404)
        if isinstance(exc, oracledb.Error) and getattr(exc.args[0], "code", None) in (
            54,
            60,
            30006,
        ):
            return JSONResponse(
                {
                    "detail": "El registro está siendo utilizado por otra operación. Espera unos segundos y vuelve a intentar.",
                    "code": "record_busy",
                },
                status_code=423,
            )
        status = (
            400
            if isinstance(exc, (BusinessError, ValueError))
            or getattr(exc, "code", None) in (121, 11000)
            or isinstance(exc, oracledb.IntegrityError)
            else 503
        )
        if isinstance(exc, PermissionError):
            status = 403
        correlation = getattr(request.state, "request_id", str(uuid.uuid4()))
        if status >= 500:
            operations.event(
                "request_failed",
                error_id=correlation,
                error_type=type(exc).__name__,
                code=getattr(exc.args[0], "code", None) if exc.args else None,
            )
        return JSONResponse(
            {"detail": user_message(exc), "request_id": correlation}, status_code=status
        )

    @app.exception_handler(FormValidationError)
    async def form_failure(request, exc):
        return JSONResponse(
            {"detail": str(exc), "errors": exc.errors, "scope": exc.scope}, status_code=422
        )

    @app.exception_handler(changes.Conflict)
    async def conflict(request, exc):
        return JSONResponse({"detail": str(exc), "code": "version_conflict"}, status_code=409)

    @app.exception_handler(changes.VersionRequired)
    async def missing_version(request, exc):
        return JSONResponse({"detail": str(exc), "code": "version_required"}, status_code=428)
