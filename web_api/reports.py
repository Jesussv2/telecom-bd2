"""Consultas acotadas y de solo lectura. Los meses se interpretan en Lima."""

from app.database import BUSINESS_SCHEMA as SCHEMA
import re
from datetime import datetime, timezone
from decimal import Decimal
from app.numbers import exact_total
from app.metadata import LIMA, fields
from web_api.validation import FormValidationError
from web_api.geography import station_ids, decorate, validate_filter, by_code

MAX_ROWS = 5000
CONFIG = {
    "pagos": {
        "title": "Pagos mensuales",
        "states": ["REGISTRADO", "ANULADO"],
        "default": "REGISTRADO",
        "columns": [
            ("operacion", "Operación"),
            ("cliente", "Cliente"),
            ("contrato", "Contrato"),
            ("fecha", "Fecha de pago"),
            ("periodo", "Periodo"),
            ("medio", "Medio"),
            ("estado", "Estado"),
            ("monto", "Monto (S/)"),
        ],
    },
    "consumos": {
        "title": "Consumo de servicios",
        "states": [],
        "default": "",
        "columns": [
            ("linea", "Línea"),
            ("cliente", "Cliente"),
            ("servicio", "Servicio"),
            ("cantidad", "Cantidad"),
            ("unidad", "Unidad"),
        ],
    },
    "solicitudes": {
        "title": "Seguimiento de solicitudes",
        "states": ["PENDIENTES", "ABIERTA", "EN_PROCESO", "CERRADA"],
        "default": "PENDIENTES",
        "columns": [
            ("codigo", "Solicitud"),
            ("linea", "Línea"),
            ("cliente", "Cliente"),
            ("categoria", "Categoría"),
            ("prioridad", "Prioridad"),
            ("estado", "Estado"),
            ("fecha", "Apertura"),
        ],
    },
    "eventos": {
        "title": "Fallos y eventos de red",
        "states": ["FALLO_ANTENA", "RECUPERACION", "MANTENIMIENTO", "ALARMA"],
        "default": "FALLO_ANTENA",
        "columns": [
            ("fecha", "Fecha"),
            ("estacion", "Estación"),
            ("departamento", "Departamento"),
            ("distrito", "Distrito"),
            ("tipo", "Tipo"),
            ("severidad", "Severidad"),
            ("descripcion", "Descripción"),
        ],
    },
}


def month_range(month):
    if not month:
        return None, None
    if not re.fullmatch("[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise FormValidationError({"month": "Selecciona un mes válido."})
    year, number = map(int, month.split("-"))
    if not 1 <= year <= 9998:
        raise FormValidationError({"month": "El año no es válido."})
    start = datetime(year, number, 1, tzinfo=LIMA)
    end = (
        datetime(year + 1, 1, 1, tzinfo=LIMA)
        if number == 12
        else datetime(year, number + 1, 1, tzinfo=LIMA)
    )
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def sql_rows(svc, sql, binds):
    with svc.oracle() as conn, conn.cursor() as cur:
        cur.execute(sql, binds)
        names = [description[0].lower() for description in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchmany(MAX_ROWS + 1)]


def decimal_total(rows, key):
    return sum((Decimal(str(row[key])) for row in rows), Decimal("0")).quantize(Decimal("0.01"))


def selected_rows(svc, sql, key, ids):
    rows = []
    ids = sorted(set(ids))
    if not ids:
        return rows
    with svc.oracle() as conn, conn.cursor() as cur:
        for offset in range(0, len(ids), 800):
            binds = {f"v{i}": value for i, value in enumerate(ids[offset : offset + 800])}
            cur.execute(
                sql + " WHERE " + key + " IN (" + ",".join(":" + name for name in binds) + ")",
                binds,
            )
            names = [description[0].lower() for description in cur.description]
            rows.extend(dict(zip(names, row)) for row in cur.fetchmany(MAX_ROWS + 1))
    return rows


def build(svc, kind, month="", state=None, geo="", station=None):
    if kind not in CONFIG:
        raise FormValidationError({"report": "Reporte no reconocido."})
    config = CONFIG[kind]
    state = config["default"] if state is None else state
    if state not in [""] + config["states"]:
        raise FormValidationError({"state": "Selecciona un filtro válido para este reporte."})
    if (geo or station) and kind != "eventos":
        raise FormValidationError(
            {"geo": "Este reporte se consulta por mes; no tiene una ubicación fija de estación."}
        )
    validate_filter(geo)
    start, end = month_range(month)
    summary = []
    groups = []
    binds = {}
    where = []
    if start:
        binds.update(start_date=start.replace(tzinfo=None), end_date=end.replace(tzinfo=None))
    if kind == "pagos":
        if start:
            where.append("p.fecha_pago>=:start_date AND p.fecha_pago<:end_date")
        if state:
            where.append("p.estado=:state")
            binds["state"] = state
        sql = f"SELECT p.numero_operacion AS operacion,c.nombre AS cliente,ct.codigo AS contrato,p.fecha_pago AS fecha,p.periodo,p.medio,p.estado,p.monto FROM {SCHEMA}.PAGO p JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=p.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente"
        rows = sql_rows(
            svc,
            sql
            + (" WHERE " + " AND ".join(where) if where else "")
            + " ORDER BY p.fecha_pago DESC,p.id_pago DESC",
            binds,
        )
        registered = [r for r in rows if r["estado"] == "REGISTRADO"]
        summary = [
            {
                "label": "Recaudado registrado",
                "value": decimal_total(registered, "monto"),
                "unit": "PEN",
            },
            {"label": "Pagos registrados", "value": len(registered)},
            {"label": "Pagos anulados", "value": len(rows) - len(registered)},
        ]
    elif kind == "solicitudes":
        if start:
            where.append("s.fecha_apertura>=:start_date AND s.fecha_apertura<:end_date")
        if state == "PENDIENTES":
            where.append("s.estado IN ('ABIERTA','EN_PROCESO')")
        elif state:
            where.append("s.estado=:state")
            binds["state"] = state
        sql = f"SELECT s.codigo,l.numero AS linea,c.nombre AS cliente,s.categoria,s.prioridad,s.estado,s.fecha_apertura AS fecha FROM {SCHEMA}.SOLICITUD_ATENCION s JOIN {SCHEMA}.LINEA l ON l.id_linea=s.id_linea JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente"
        rows = sql_rows(
            svc,
            sql
            + (" WHERE " + " AND ".join(where) if where else "")
            + " ORDER BY s.fecha_apertura DESC,s.id_solicitud DESC",
            binds,
        )
        summary = [
            {"label": label, "value": sum(r["estado"] == code for r in rows)}
            for code, label in [
                ("ABIERTA", "Abiertas"),
                ("EN_PROCESO", "En proceso"),
                ("CERRADA", "Cerradas"),
            ]
        ]
    elif kind == "consumos":
        condition = {"fecha": {"$gte": start, "$lt": end}} if start else {}
        grouped = list(
            svc.db.consumos_servicio.aggregate(
                [
                    {"$match": condition},
                    {
                        "$group": {
                            "_id": {
                                "id_linea": "$id_linea",
                                "servicio": "$servicio",
                                "unidad": "$unidad",
                            },
                            "cantidad": {"$sum": {"$toDecimal": "$cantidad"}},
                        }
                    },
                    {"$sort": {"_id.id_linea": 1, "_id.servicio": 1}},
                    {"$limit": MAX_ROWS + 1},
                ]
            )
        )
        lines = selected_rows(
            svc,
            f"SELECT l.id_linea,l.numero AS linea,c.nombre AS cliente FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente",
            "l.id_linea",
            [r["_id"]["id_linea"] for r in grouped],
        )
        lookup = {r["id_linea"]: r for r in lines}
        rows = [
            dict(
                linea=lookup.get(r["_id"]["id_linea"], {}).get("linea", "Referencia no disponible"),
                cliente=lookup.get(r["_id"]["id_linea"], {}).get(
                    "cliente", "Referencia no disponible"
                ),
                servicio=r["_id"]["servicio"],
                unidad=r["_id"]["unidad"],
                cantidad=r["cantidad"],
            )
            for r in grouped
        ]
        try:
            summary = [
                {
                    "label": label,
                    "value": exact_total(r["cantidad"] for r in rows if r["servicio"] == service),
                    "unit": unit,
                }
                for service, label, unit in [
                    ("DATOS", "Datos consumidos", "MB"),
                    ("VOZ", "Llamadas consumidas", "MIN"),
                    ("SMS", "Mensajes consumidos", "SMS"),
                ]
            ]
        except (ValueError, ArithmeticError):
            raise FormValidationError(
                {
                    "filters": "El consumo contiene valores no finitos o un total fuera de rango. Revisa los registros o acota los filtros."
                }
            ) from None
    else:
        condition = {"fecha": {"$gte": start, "$lt": end}} if start else {}
        if state:
            condition["tipo"] = state
        ids = station_ids(svc, geo)
        station_record = None
        if station is not None:
            station_record = svc.get("ESTACION_BASE", str(station))
            if station_record is None:
                raise FormValidationError({"station": "La estación no existe."})
            ids = [station] if ids is None else [station] if station in ids else []
        if ids is not None:
            condition["id_estacion"] = {"$in": ids}
        documents = list(
            svc.db.eventos_red.find(condition).sort([("fecha", -1), ("_id", 1)]).limit(MAX_ROWS + 1)
        )
        station_rows = selected_rows(
            svc,
            "SELECT " + ",".join(fields("ESTACION_BASE")) + f" FROM {SCHEMA}.ESTACION_BASE",
            "id_estacion",
            [r["id_estacion"] for r in documents],
        )
        station_rows = decorate(svc, station_rows)
        stations = {row["id_estacion"]: row for row in station_rows}
        rows = []
        totals = {}
        for doc in documents:
            ref = stations.get(doc["id_estacion"], {})
            total = totals.setdefault(
                doc["id_estacion"],
                {"label": ref.get("nombre", "Referencia no disponible"), "value": 0},
            )
            total["value"] += 1
            rows.append(
                dict(
                    fecha=doc["fecha"],
                    estacion=ref.get("nombre", "Referencia no disponible"),
                    departamento=ref.get("departamento_nombre", "Sin clasificar"),
                    distrito=ref.get("distrito", "Sin clasificar"),
                    tipo=doc["tipo"],
                    severidad=doc["severidad"],
                    descripcion=doc["descripcion"],
                )
            )
        groups = sorted(totals.values(), key=lambda row: (-row["value"], row["label"]))
        summary = [
            {"label": "Eventos encontrados", "value": len(rows)},
            {"label": "Severidad crítica", "value": sum(r["severidad"] == "CRITICA" for r in rows)},
            {"label": "Estaciones con eventos", "value": len(totals)},
        ]
    if len(rows) > MAX_ROWS:
        raise FormValidationError(
            {
                "filters": f"El reporte supera {MAX_ROWS} filas. Acota los filtros antes de descargar."
            }
        )
    zone = "Todo el país"
    if geo == "pending":
        zone = "Estaciones sin clasificar"
    elif geo:
        catalog_map = by_code()
        first = (
            catalog_map[geo]
            if len(geo) == 6 and geo in catalog_map
            else next(r for r in catalog_map.values() if r["ubigeo"].startswith(geo))
        )
        zone = (
            first["departamento"]
            + (" / " + first["provincia"] if len(geo) >= 4 else "")
            + (" / " + first["distrito"] if len(geo) == 6 else "")
        )
    if station:
        chosen = station_record if kind == "eventos" else svc.get("ESTACION_BASE", str(station))
        zone += " / " + chosen["nombre"]
    filters = {"month": month, "state": state, "geo": geo, "station": station}
    description = (
        "Mes: "
        + (month or "Todo el historial")
        + " | "
        + ("Tipo" if kind == "eventos" else "Estado")
        + ": "
        + (state.replace("_", " ").capitalize() if state else "Todos")
    )
    if kind == "consumos":
        description = "Mes: " + (month or "Todo el historial") + " | Servicios: Datos, voz y SMS"
    if kind == "eventos":
        description += " | Zona: " + zone
    return {
        "kind": kind,
        "title": config["title"],
        "columns": [{"key": key, "label": label} for key, label in config["columns"]],
        "rows": rows,
        "total": len(rows),
        "summary": summary,
        "groups": groups,
        "filters": filters,
        "description": description,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "timezone": "America/Lima",
    }
