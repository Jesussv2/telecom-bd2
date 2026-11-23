"""API local autenticada sobre los servicios de negocio compartidos de app/."""

import json
import os
import threading
from pathlib import Path
from fastapi import Request, Response, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from app.serialization import json_safe as safe
from app.metadata import GROUPS, LABELS, fields, label, mongo_schema
from app.presentation import COLUMNS, SECTIONS, SINGULAR, creation_title, filter_field
from scripts.modelo_telecom import TABLES, COLLECTIONS
from web_api.validation import INPUT_RULES, INTERNAL_CODE_TABLES
from web_api import geography, reports, report_export, changes, audit, integrity

from web_api.models import (
    Login,
    Values,
    Contract,
    UserCreate,
    UserUpdate,
    PasswordChange,
    PasswordReset,
    Repair,
)


ROOT = Path(__file__).resolve().parents[1]
COOKIE = "telecom_session"


def mount_routes(app, state, services, deps, operations, exporter):
    session, administrator, service, writer, entity, values, precondition = (
        getattr(deps, k)
        for k in (
            "session",
            "administrator",
            "service",
            "writer",
            "entity",
            "values",
            "precondition",
        )
    )

    @app.get("/api/health")
    def health():
        return operations.liveness()

    @app.get("/api/status")
    def status():
        return operations.public_snapshot()

    @app.get("/api/ready")
    def ready():
        result = operations.public_snapshot()
        return JSONResponse(result, status_code=200 if result["status"] == "ready" else 503)

    @app.get("/api/operations")
    def operation_status(entry=Depends(administrator)):
        return operations.snapshot()

    @app.post("/api/auth/login")
    def login(body: Login, request: Request, response: Response):
        token, user = state.login(
            body.username.strip().lower(),
            body.password,
            request.client.host if request.client else "local",
        )
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            samesite="strict",
            secure=os.environ.get("WEB_SECURE_COOKIES") == "1",
            max_age=28800,
            path="/",
        )
        return user

    @app.get("/api/auth/me")
    def me(entry=Depends(session)):
        return entry

    @app.post("/api/auth/logout")
    def logout(request: Request, response: Response, entry=Depends(session)):
        state.logout(request.cookies.get(COOKIE, ""), entry["username"])
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @app.post("/api/auth/password")
    def password(body: PasswordChange, response: Response, entry=Depends(session)):
        state.password(entry["username"], body.password, entry["username"], body.current)
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @app.get("/api/users")
    def users_list(entry=Depends(administrator)):
        return {"rows": state.users()}

    @app.post("/api/users", status_code=201)
    def user_create(body: UserCreate, entry=Depends(administrator)):
        return {
            "username": state.create_user(
                body.username, body.display, body.role, body.admin, body.password, entry["username"]
            )
        }

    @app.put("/api/users/{username}")
    def user_update(username: str, body: UserUpdate, entry=Depends(administrator)):
        state.update_user(
            username, body.display, body.role, body.admin, body.active, entry["username"]
        )
        return {"ok": True}

    @app.post("/api/users/{username}/password")
    def user_reset(username: str, body: PasswordReset, entry=Depends(administrator)):
        state.password(username, body.password, entry["username"])
        return {"ok": True}

    @app.get("/api/integrity")
    def integrity_history(entry=Depends(session)):
        return {"runs": state.runs(), "interval_seconds": operations.interval}

    @app.get("/api/performance")
    def performance(entry=Depends(session)):
        file = ROOT / "evidencias/correcciones_rendimiento/resultado.json"
        if not file.exists():
            file = ROOT / "evidencias/rendimiento/resultado.json"
        if not file.exists():
            raise HTTPException(404, "Todavía no se registró una medición local.")
        return json.loads(file.read_text(encoding="utf-8"))

    @app.post("/api/integrity/run")
    def integrity_run(entry=Depends(administrator)):
        return operations.run_integrity(entry["username"])

    @app.post("/api/integrity/repair")
    def integrity_repair(body: Repair, request: Request, entry=Depends(administrator)):
        if entry["role"] != "operator":
            raise HTTPException(403, "La corrección requiere permisos de operador.")
        result = integrity.repair(
            services["operator"],
            body.collection,
            body.key,
            body.replacements,
            precondition(request),
            entry["username"],
            body.reason,
        )
        with state.db(True) as run:
            state.event(
                run,
                entry["username"],
                "CORREGIR_REFERENCIAS",
                json.dumps(result, ensure_ascii=False),
            )
        return result

    @app.get("/api/openapi")
    def spec(svc=Depends(writer)):
        return app.openapi()

    @app.get("/api/meta")
    def metadata(entry=Depends(session)):
        result = {}
        ref_tables = {next(iter(fields(t))): t for t in TABLES}
        for name in list(TABLES) + list(COLLECTIONS):
            descriptors = {}
            for key, spec in fields(name).items():
                descriptor = dict(spec, label=label(key), **INPUT_RULES.get(name, {}).get(key, {}))
                if key in ref_tables and not spec.get("readonly"):
                    descriptor["ref"] = [ref_tables[key], key]
                leaf = key.split(".")[-1]
                if (
                    spec["kind"] == "json"
                    and spec["spec"].get("bsonType") == "array"
                    and leaf in ref_tables
                ):
                    descriptor["item_ref"] = [ref_tables[leaf], leaf]
                    descriptor["label"] = {
                        "id_antena": "Antenas relacionadas",
                        "id_equipo": "Equipos relacionados",
                    }.get(leaf, label(leaf))
                if name in COLLECTIONS and "." in key:
                    parent, child = key.split(".", 1)
                    root = mongo_schema(name)
                    group = root.get("properties", {}).get(parent, {})
                    if parent not in root.get("required", []) and child in group.get(
                        "required", []
                    ):
                        descriptor["required_with_group"] = parent
                descriptors[key] = descriptor
            if name in INTERNAL_CODE_TABLES and "codigo" in descriptors:
                descriptors["codigo"]["immutable"] = True
                descriptors["codigo"]["hint"] = "Código generado automáticamente por el sistema."
            if name == "CLIENTE" and "fecha_registro" in descriptors:
                descriptors["fecha_registro"]["immutable"] = True
                descriptors["fecha_registro"]["hint"] = (
                    "Asignada automáticamente al guardar (hora local de Lima)."
                )
            if name == "SOLICITUD_ATENCION" and "fecha_apertura" in descriptors:
                descriptors["fecha_apertura"]["immutable"] = True
                descriptors["fecha_apertura"]["hint"] = (
                    "Asignada automáticamente al abrir la solicitud (hora local de Lima)."
                )
            if name == "consumos_servicio" and "unidad" in descriptors:
                descriptors["unidad"]["immutable"] = True
                descriptors["unidad"]["hint"] = "Se ajusta automáticamente según el servicio."
            if name == "ESTACION_BASE":
                descriptors["distrito"]["readonly"] = True
                descriptors.update(geography.VIRTUAL)
            result[name] = {
                "label": LABELS[name],
                "singular": SINGULAR[name],
                "create_label": creation_title(name),
                "fields": descriptors,
                "columns": COLUMNS[name],
                "sections": SECTIONS.get(name, []),
                "primary": next(iter(fields(name))) if name in TABLES else "_id",
                "filter": filter_field(name),
                "storage": "Oracle" if name in TABLES else "MongoDB",
            }
            result[name]["geography_filter"] = name in geography.GEO_MODULES
            if name == "ESTACION_BASE":
                result[name]["columns"] = [
                    "codigo",
                    "nombre",
                    "departamento",
                    "provincia",
                    "distrito",
                    "estado",
                ]
        return {"groups": GROUPS, "entities": result}

    @app.get("/api/dashboard")
    def dashboard(svc=Depends(service)):
        return safe(svc.dashboard())

    @app.get("/api/lines/search")
    def line_search(
        q: str = Query("", max_length=150),
        page: int = Query(0, ge=0, le=1000),
        svc=Depends(service),
    ):
        return safe(svc.line_search(q, page))

    @app.get("/api/lines/{line_id}/dossier")
    def dossier(line_id: int, svc=Depends(service)):
        return safe(svc.dossier(line_id))

    @app.get("/api/geography")
    def geography_catalog(entry=Depends(session)):
        return {
            "rows": geography.catalog(),
            "source": json.loads(
                (ROOT / "web_api/data/ubigeo_fuente.json").read_text(encoding="utf-8")
            ),
        }

    @app.get("/api/report-options")
    def report_options(entry=Depends(session)):
        return {
            key: {
                "title": value["title"],
                "states": value["states"],
                "default": value["default"],
                "geography": key == "eventos",
            }
            for key, value in reports.CONFIG.items()
        }

    @app.get("/api/reports/{kind}")
    def report(
        kind: str,
        month: str = Query("", max_length=7),
        state: str | None = Query(None, max_length=20),
        geo: str = Query("", max_length=7),
        station: int | None = Query(None, ge=1),
        svc=Depends(service),
    ):
        return safe(reports.build(svc, kind, month, state, geo, station))

    pdf_lock = threading.Lock()
    pdf_active = set()

    @app.get("/api/reports/{kind}/download")
    def download_report(
        kind: str,
        format: str = Query("csv", pattern="^(csv|pdf)$"),
        month: str = Query("", max_length=7),
        state: str | None = Query(None, max_length=20),
        geo: str = Query("", max_length=7),
        station: int | None = Query(None, ge=1),
        entry=Depends(session),
        svc=Depends(service),
    ):
        user_key = entry["username"]
        if format == "pdf":
            with pdf_lock:
                if user_key in pdf_active:
                    raise HTTPException(
                        429, "Ya tienes una exportación PDF en curso. Espera a que termine."
                    )
                pdf_active.add(user_key)
        try:
            result = reports.build(svc, kind, month, state, geo, station)
            data = exporter.build(result) if format == "pdf" else report_export.csv_bytes(result)
        finally:
            if format == "pdf":
                with pdf_lock:
                    pdf_active.discard(user_key)
        filename = "telecom-" + kind + ("-" + month if month else "-historial") + "." + format
        return Response(
            content=data,
            media_type="application/pdf" if format == "pdf" else "text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.get("/api/choices/{name}")
    def choices(
        name: str,
        q: str = Query("", max_length=150),
        limit: int = Query(1000, ge=1, le=1000),
        selected: int | None = Query(None, ge=1),
        station: int | None = Query(None, ge=1),
        svc=Depends(service),
    ):
        if name not in TABLES:
            raise HTTPException(404, "Referencia no encontrada.")
        return safe(svc.choices_page(name, q, limit, selected, station))

    @app.get("/api/audit")
    def audit_history(
        entity: str = Query("", max_length=40),
        record: str = Query("", max_length=80),
        action: str = Query("", max_length=10),
        user: str = Query("", max_length=100),
        page: int = Query(1, ge=1, le=1000),
        svc=Depends(service),
    ):
        return safe(audit.page(svc, entity, record, action, user, page))

    @app.get("/api/audit/{engine}/{event_id}")
    def audit_detail(engine: str, event_id: str, svc=Depends(service)):
        row = audit.detail(svc, engine, event_id)
        if row is None:
            raise HTTPException(404, "El evento de auditoría no existe.")
        return safe(row)

    @app.get("/api/entities/{name}")
    def records(
        name: str,
        q: str = Query("", max_length=150),
        status: str | None = None,
        page: int = Query(1, ge=1),
        page_size: int = Query(25, ge=1, le=100),
        sort: str | None = None,
        desc: bool = False,
        geo: str = Query("", max_length=7),
        svc=Depends(service),
    ):
        entity(name)
        field = filter_field(name)
        condition = (field, status) if status else None
        if geo:
            rows, total, page = geography.page(
                svc, name, q, condition, page_size, (page - 1) * page_size, sort, desc, geo
            )
        else:
            total = svc.count(name, q, condition)
            page = min(page, max(1, (total + page_size - 1) // page_size))
            rows = svc.list(name, q, page_size, (page - 1) * page_size, condition, sort, desc)
        return {
            "rows": safe([changes.tagged(row) for row in rows]),
            "references": svc.reference_labels(name, rows),
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @app.get("/api/entities/{name}/next-code")
    def next_code(
        name: str,
        geo: str = Query("", max_length=6),
        station: int | None = Query(None, ge=1),
        svc=Depends(service),
    ):
        entity(name)
        return safe(svc.suggest_code(name, geo, station))

    @app.get("/api/entities/{name}/{key}")
    def record(name: str, key: str, response: Response, svc=Depends(service)):
        entity(name)
        row = svc.get(name, key)
        if row is None:
            raise HTTPException(404, "El registro ya no existe.")
        response.headers["ETag"] = '"' + changes.version(row) + '"'
        return safe(changes.tagged(row))

    @app.get("/api/entities/{name}/{key}/details")
    def record_details(name: str, key: str, svc=Depends(service)):
        entity(name)
        row = svc.get(name, key)
        if row is None:
            raise HTTPException(404, "El registro ya no existe.")
        return {"row": safe(changes.tagged(row)), "references": svc.reference_labels(name, [row])}

    @app.post("/api/entities/{name}", status_code=201)
    def create(
        name: str,
        body: Values,
        request: Request,
        entry=Depends(session),
        svc=Depends(writer),
    ):
        key = svc.save(
            name,
            values(name, body.values),
            actor=entry["username"],
            request_id=request.state.request_id,
        )
        return {"id": safe(key)}

    @app.put("/api/entities/{name}/{key}")
    def update(
        name: str,
        key: str,
        body: Values,
        request: Request,
        entry=Depends(session),
        svc=Depends(writer),
    ):
        svc.save(
            name,
            values(name, body.values),
            key,
            precondition(request),
            entry["username"],
            request_id=request.state.request_id,
        )
        return {"id": key}

    @app.delete("/api/entities/{name}/{key}")
    def delete(name: str, key: str, request: Request, entry=Depends(session), svc=Depends(writer)):
        entity(name)
        svc.delete(
            name,
            key,
            precondition(request),
            entry["username"],
            request_id=request.state.request_id,
        )
        return {"ok": True}

    @app.post("/api/contracts", status_code=201)
    def new_contract(
        body: Contract,
        request: Request,
        entry=Depends(session),
        svc=Depends(writer),
    ):
        contract = values("CONTRATO", body.contract)
        line = values("LINEA", body.line)
        cid, lid = svc.new_contract(
            contract, line, entry["username"], request_id=request.state.request_id
        )
        return {"id": cid, "line_id": lid}
