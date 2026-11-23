"""Composición de la API; servicios, rutas, seguridad y operación en módulos propios."""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.serialization import json_safe as safe
from web_api.services import WebService
from web_api.identity import Store
from web_api.security import dependencies
from web_api.http import configure_http
from web_api.routes import mount_routes
from web_api.operations import Operations
from web_api.export_worker import PdfExporter

__all__ = ["create_app", "WebService", "safe"]
ROOT = Path(__file__).resolve().parents[1]


def create_app(login_config=None, services=None, state=None):
    supplied = services is not None
    owned_state = state is None
    users = (
        login_config
        if login_config is not None
        else json.loads(
            os.environ.pop("WEB_LOGIN_CONFIG") if not supplied else os.environ["WEB_LOGIN_CONFIG"]
        )
    )
    state = state or (
        Store(test_path=":memory:")
        if supplied
        else Store(json.loads(os.environ.pop("WEB_AUTH_CONFIG")))
    )
    state.seed(users)
    if services is None:
        configs = json.loads(os.environ.pop("WEB_DB_CONFIG"))
        services = {
            role: WebService(config, readonly=role == "reader") for role, config in configs.items()
        }
    operations = Operations(
        services,
        state,
        int(os.environ.get("WEB_INTEGRITY_INTERVAL", "900")),
        log_dir=False if supplied else None,
    )
    exporter = PdfExporter(workers=0 if supplied else 2)

    @asynccontextmanager
    async def lifespan(app):
        if not supplied:
            operations.start()
        yield
        if not supplied:
            import asyncio

            await asyncio.to_thread(operations.close)
            await asyncio.to_thread(exporter.close)
            for service in services.values():
                service.close()
            if owned_state:
                state.close()

    app = FastAPI(
        title="Telecom Operations API",
        version="2.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.identity = state
    app.state.operations = operations
    configure_http(app, operations)
    mount_routes(app, state, services, dependencies(state, services), operations, exporter)
    dist = ROOT / "web" / "dist"
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/")
    def index():
        return FileResponse(dist / "index.html")

    return app
