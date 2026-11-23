"""API local autenticada sobre los servicios de negocio compartidos de app/."""

from app.database import BUSINESS_SCHEMA as SCHEMA
from datetime import datetime, timezone
import re
import threading
import uuid
from decimal import Decimal
from bson import ObjectId
import oracledb
from pymongo import MongoClient
from app.service import BusinessError, Service, parse_date
from app.metadata import fields
from scripts.modelo_telecom import TABLES
from web_api.validation import FormValidationError, INTERNAL_CODE_TABLES, validate_form
from web_api import geography, changes


class WebService(Service):
    def __init__(self, config, readonly=False):
        self.readonly = readonly
        self.oracle_user = config["oracle_user"]
        self.oracle_password = config["oracle_password"]
        self.dsn = config["oracle_dsn"]
        self.mongo = MongoClient(
            config["mongo_host"],
            int(config["mongo_port"]),
            username=config["mongo_user"],
            password=config["mongo_password"],
            authSource=config["mongo_auth_source"],
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            directConnection=config.get("mongo_direct_connection", False),
            tz_aware=True,
        )
        self.db = self.mongo[config["mongo_db"]]
        self._pool_lock = threading.Lock()
        self._closed = False
        self.pool = oracledb.create_pool(
            user=self.oracle_user,
            password=self.oracle_password,
            dsn=self.dsn,
            min=1,
            max=8,
            increment=1,
            getmode=oracledb.POOL_GETMODE_TIMEDWAIT,
            wait_timeout=5000,
            tcp_connect_timeout=5,
        )

    def oracle(self):
        with self._pool_lock:
            if self._closed:
                raise RuntimeError("El servicio ya está cerrado.")
        conn = self.pool.acquire()
        conn.call_timeout = 10000
        return conn

    def close(self):
        self.mongo.close()
        with self._pool_lock:
            if self._closed:
                return
            self._closed = True
            self.pool.close(force=True)

    def get(self, name, key):
        self.check_name(name)
        if name in TABLES:
            with self.oracle() as conn, conn.cursor() as cur:
                return changes.oracle_record(cur, name, key)
        return self.db[name].find_one({"_id": ObjectId(key)})

    def line_search(self, q="", page=0):
        with self.oracle() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT l.id_linea,l.numero,c.nombre,c.tipo_documento,c.numero_documento,p.nombre,l.estado FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente JOIN {SCHEMA}.PLAN_SERVICIO p ON p.id_plan=ct.id_plan WHERE (:q IS NULL OR INSTR(l.numero,:q)>0 OR INSTR(UPPER(c.nombre),UPPER(:q))>0 OR INSTR(c.numero_documento,:q)>0) ORDER BY l.numero,l.id_linea OFFSET :offset ROWS FETCH NEXT 16 ROWS ONLY",
                q=q.strip() or None,
                offset=page * 15,
            )
            rows = cur.fetchall()
        return {
            "rows": [
                dict(
                    zip(
                        [
                            "id",
                            "numero",
                            "cliente",
                            "tipo_documento",
                            "documento",
                            "plan",
                            "estado",
                        ],
                        r,
                    )
                )
                for r in rows[:15]
            ],
            "more": len(rows) > 15,
        }

    def dossier(self, line_id):
        result = super().dossier(line_id)
        with self.oracle() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT c.tipo_documento,c.numero_documento,ct.codigo,ct.estado,ct.fecha_inicio,ct.fecha_fin FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente WHERE l.id_linea=:id",
                id=line_id,
            )
            row = cur.fetchone()
            if row is None:
                raise BusinessError("La línea seleccionada ya no existe.")
            result.update(
                zip(
                    [
                        "tipo_documento",
                        "documento",
                        "contrato",
                        "estado_contrato",
                        "fecha_inicio",
                        "fecha_fin",
                    ],
                    row,
                )
            )
            cur.execute(
                f"SELECT p.numero_operacion,p.fecha_pago,p.periodo,p.monto,p.estado FROM {SCHEMA}.PAGO p JOIN {SCHEMA}.LINEA l ON l.id_contrato=p.id_contrato WHERE l.id_linea=:id ORDER BY p.fecha_pago DESC,p.id_pago DESC FETCH NEXT 20 ROWS ONLY",
                id=line_id,
            )
            result["pagos"] = [
                dict(zip(["operacion", "fecha_pago", "periodo", "monto", "estado"], r))
                for r in cur.fetchall()
            ]
            ids = sorted({r["id_antena"] for r in result["conexiones"]})
            antennas = {}
            for offset in range(0, len(ids), 900):
                binds = {f"a{i}": v for i, v in enumerate(ids[offset : offset + 900])}
                cur.execute(
                    f"SELECT id_antena,codigo FROM {SCHEMA}.ANTENA WHERE id_antena IN ("
                    + ",".join(":" + k for k in binds)
                    + ")",
                    binds,
                )
                antennas.update(cur.fetchall())
            for row in result["conexiones"]:
                row["antena"] = antennas.get(row["id_antena"], "Antena no disponible")
        return result

    UNIQUE_RULES = {
        "CLIENTE": [
            (
                "numero_documento",
                ("tipo_documento", "numero_documento"),
                "Ya existe un cliente con este tipo y número de documento.",
                False,
            ),
            (
                "telefono_contacto",
                ("telefono_contacto",),
                "Ya existe un cliente con este teléfono de contacto.",
                False,
            ),
        ],
        "PLAN_SERVICIO": [
            ("codigo", ("codigo",), "Ya existe un plan con este código.", True),
            ("nombre", ("nombre",), "Ya existe un plan con este nombre.", True),
        ],
        "ESTACION_BASE": [
            ("codigo", ("codigo",), "Ya existe una estación con este código.", True),
            ("nombre", ("nombre",), "Ya existe una estación con este nombre.", True),
        ],
        "CONTRATO": [
            ("codigo", ("codigo",), "Ya existe un contrato con este código.", True),
        ],
        "ANTENA": [
            ("codigo", ("codigo",), "Ya existe una antena con este código.", True),
        ],
        "EQUIPO": [
            (
                "numero_serie",
                ("numero_serie",),
                "Ya existe un equipo con este número de serie.",
                True,
            ),
        ],
        "LINEA": [
            ("numero", ("numero",), "Esta línea ya está registrada.", False),
            ("iccid", ("iccid",), "Ya existe una línea con este ICCID.", True),
            ("id_contrato", ("id_contrato",), "Este contrato ya tiene una línea asignada.", False),
        ],
        "PAGO": [
            (
                "numero_operacion",
                ("numero_operacion",),
                "Ya existe un pago con este número de operación.",
                True,
            ),
        ],
        "SOLICITUD_ATENCION": [
            ("codigo", ("codigo",), "Ya existe una solicitud con este código.", True),
        ],
    }

    CODE_SUGGESTIONS = {
        "PLAN_SERVICIO": ("codigo", "PE-POST-", 3),
        "ESTACION_BASE": ("codigo", "PE-EST-", 3),
        "CONTRATO": ("codigo", "PE-CT-2026-", 4),
        "ANTENA": ("codigo", "PE-ANT-", 3),
        "EQUIPO": ("numero_serie", "PE-EQ-", 4),
        "PAGO": ("numero_operacion", "PE-OP-2026-", 6),
        "SOLICITUD_ATENCION": ("codigo", "PE-AT-2026-", 4),
    }

    def _station_acronym(self, cur, station_id):
        cur.execute(
            f"""
            SELECT e.codigo, u.ubigeo
            FROM {SCHEMA}.ESTACION_BASE e
            LEFT JOIN {SCHEMA}.ESTACION_UBIGEO u ON u.id_estacion=e.id_estacion
            WHERE e.id_estacion=:id
            """,
            {"id": int(station_id)},
        )
        row = cur.fetchone()
        if not row:
            return None
        code, ubigeo = row
        match = re.match(r"^PE-([A-Z]{3})-", str(code or "").upper())
        if match and match.group(1) != "EST":
            return match.group(1)
        if ubigeo:
            return geography.location_acronym(ubigeo)
        return None

    def suggest_code(self, name, geo="", station_id=None):
        self.check_name(name)
        spec = self.CODE_SUGGESTIONS.get(name)
        if not spec:
            return {"field": None, "value": None}
        column, prefix, width = spec
        if name == "ESTACION_BASE" and geo:
            prefix = f"PE-{geography.location_acronym(geo)}-"
        with self.oracle() as conn, conn.cursor() as cur:
            if name in ("ANTENA", "EQUIPO") and station_id is not None:
                sigla = self._station_acronym(cur, station_id)
                if sigla:
                    prefix = f"PE-ANT-{sigla}-" if name == "ANTENA" else f"PE-EQ-{sigla}-"
            cur.execute(
                f"SELECT MAX(TO_NUMBER(REGEXP_SUBSTR(TRIM({column}), '[0-9]{{1,9}}$'))) "
                f"FROM {SCHEMA}.{name} WHERE REGEXP_LIKE(TRIM({column}), '[0-9]+$')"
            )
            row = cur.fetchone()
            number = (int(row[0]) if row and row[0] is not None else 0) + 1
            candidate = f"{prefix}{number:0{width}d}"
            while True:
                cur.execute(
                    f"SELECT 1 FROM {SCHEMA}.{name} WHERE UPPER(TRIM({column}))=:cand FETCH FIRST 1 ROWS ONLY",
                    {"cand": candidate.upper()},
                )
                if cur.fetchone() is None:
                    break
                number += 1
                candidate = f"{prefix}{number:0{width}d}"
        return {"field": column, "value": candidate}

    def check_unique(self, name, values, key=None, scope=None):
        rules = self.UNIQUE_RULES.get(name)
        if not rules:
            return
        primary = next(iter(fields(name)))
        errors = {}
        with self.oracle() as conn, conn.cursor() as cur:
            for field, keys, message, case_insensitive in rules:
                if name == "LINEA" and field == "id_contrato" and scope == "line":
                    continue
                if any(values.get(k) in (None, "") for k in keys):
                    continue
                clauses = [
                    f"REGEXP_REPLACE(UPPER(TRIM({k})),'[[:space:]]+',' ')=REGEXP_REPLACE(UPPER(TRIM(:{k})),'[[:space:]]+',' ')"
                    if case_insensitive
                    else f"{k}=:{k}"
                    for k in keys
                ]
                binds = {k: values[k] for k in keys}
                if key is not None:
                    clauses.append(f"{primary}<>:record_key")
                    binds["record_key"] = int(key)
                cur.execute(
                    f"SELECT COUNT(*) FROM {SCHEMA}.{name} WHERE " + " AND ".join(clauses), binds
                )
                if cur.fetchone()[0]:
                    errors[field] = message
        if errors:
            raise FormValidationError(errors, scope)

    def save(self, name, values, key=None, expected=None, actor="sistema", request_id=None):
        self.write_allowed()
        self.check_name(name)
        payload = dict(values)
        if key is None and name == "CLIENTE":
            payload["fecha_registro"] = (
                datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            )
        if key is None and name == "SOLICITUD_ATENCION":
            payload["fecha_apertura"] = (
                datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            )
        if (
            key is None
            and name in INTERNAL_CODE_TABLES
            and not str(payload.get("codigo") or "").strip()
        ):
            geo_hint = (
                str(payload.get("ubigeo") or payload.get("departamento") or "")
                if name == "ESTACION_BASE"
                else ""
            )
            station_hint = payload.get("id_estacion") if name == "ANTENA" else None
            try:
                station_hint = int(station_hint) if station_hint not in (None, "") else None
            except (TypeError, ValueError):
                station_hint = None
            payload["codigo"] = self.suggest_code(name, geo_hint, station_hint)["value"]
        if name == "ESTACION_BASE":
            place = geography.location(payload)
            cleaned = validate_form(name, dict(payload, distrito=place["distrito"]))
            cleaned.update({field: payload[field] for field in geography.VIRTUAL})
        else:
            cleaned = validate_form(name, payload)
        current = (
            self.get(name, str(key))
            if key is not None
            and (name in INTERNAL_CODE_TABLES or name in ("CLIENTE", "SOLICITUD_ATENCION"))
            else None
        )
        if key is not None and name in INTERNAL_CODE_TABLES:
            if current is not None and cleaned.get("codigo") != current.get("codigo"):
                raise FormValidationError(
                    {"codigo": "El código es generado por el sistema y no se puede modificar."}
                )
        if key is not None and name in ("CLIENTE", "SOLICITUD_ATENCION"):
            ts_field = "fecha_registro" if name == "CLIENTE" else "fecha_apertura"
            ts_msg = (
                "La fecha de registro es asignada por el sistema y no se puede modificar."
                if name == "CLIENTE"
                else "La fecha de apertura es asignada por el sistema y no se puede modificar."
            )
            if current is not None and current.get(ts_field) is not None:
                stored_dt = current[ts_field]
                if isinstance(stored_dt, datetime):
                    stored_utc = (
                        stored_dt.astimezone(timezone.utc).replace(tzinfo=None)
                        if stored_dt.tzinfo
                        else stored_dt
                    )
                else:
                    stored_utc = parse_date(stored_dt, oracle=True)
                if parse_date(cleaned[ts_field], oracle=True).replace(
                    microsecond=0
                ) != stored_utc.replace(microsecond=0):
                    raise FormValidationError({ts_field: ts_msg})
        if key is not None and expected is not None and current is not None:
            changes.check(current, expected)
        self.check_unique(name, cleaned, key)
        return changes.save(self, name, cleaned, key, expected, actor, request_id)

    def delete(self, name, key, expected=None, actor="sistema", request_id=None):
        self.write_allowed()
        self.check_name(name)
        return changes.delete(self, name, key, expected, actor, request_id)

    def list(self, name, *args, **kwargs):
        rows = super().list(name, *args, **kwargs)
        return geography.decorate(self, rows) if name == "ESTACION_BASE" else rows

    def new_contract(self, contract, line, actor="sistema", request_id=None):
        self.write_allowed()
        payload = dict(contract)
        if not str(payload.get("codigo") or "").strip():
            payload["codigo"] = self.suggest_code("CONTRATO")["value"]
        c = validate_form("CONTRATO", payload, "contract")
        self.check_unique("CONTRATO", c, scope="contract")
        line_values = validate_form("LINEA", dict(line, id_contrato=1), "line")
        self.check_unique("LINEA", line_values, scope="line")
        return changes.contract(self, c, line_values, actor, request_id or str(uuid.uuid4()))

    @staticmethod
    def reference_tables(name):
        inferred = {next(iter(fields(t))): t for t in TABLES}
        result = {}
        for key, spec in fields(name).items():
            if spec.get("readonly"):
                continue
            target = spec.get("ref")
            if target:
                result[key] = target[0]
            elif key.split(".")[-1] in inferred:
                result[key] = inferred[key.split(".")[-1]]
        return result

    @staticmethod
    def choice_label(table, row):
        if table == "CLIENTE":
            return f"{row['nombre']} · {row['tipo_documento']} {row['numero_documento']}"
        if table == "PLAN_SERVICIO":
            return f"{row['nombre']} · S/ {row['cargo_mensual']:.2f}"
        if table == "ESTACION_BASE":
            return f"{row['nombre']} · {row['distrito']}"
        return " · ".join(
            str(row[k])
            for k in ["nombre", "numero", "codigo", "numero_serie", "modelo"]
            if row.get(k)
        )[:180]

    def reference_choices(self, table, q="", limit=50, selected=None):
        rows = self.list(table, q, limit=limit)
        primary = next(iter(fields(table)))
        if selected is not None and not any(r[primary] == selected for r in rows):
            row = self.get(table, str(selected))
            if row:
                rows.insert(0, row)
        labels = self.choice_labels(table, rows)
        return [(r[primary], labels[str(r[primary])]) for r in rows]

    def choice_labels(self, table, rows):
        """Etiquetas de negocio por lote; nunca una consulta por cada opción."""
        primary = next(iter(fields(table)))
        labels = {str(row[primary]): self.choice_label(table, row) for row in rows}
        joins = {
            "CONTRATO": (
                "x.id_contrato,c.nombre,c.tipo_documento,c.numero_documento,p.nombre,l.numero",
                f"JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=x.id_cliente JOIN {SCHEMA}.PLAN_SERVICIO p ON p.id_plan=x.id_plan LEFT JOIN {SCHEMA}.LINEA l ON l.id_contrato=x.id_contrato",
            ),
            "LINEA": (
                "x.id_linea,c.nombre,c.tipo_documento,c.numero_documento,ct.codigo",
                f"JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=x.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente",
            ),
            "ANTENA": (
                "x.id_antena,e.codigo,e.nombre",
                f"JOIN {SCHEMA}.ESTACION_BASE e ON e.id_estacion=x.id_estacion",
            ),
            "EQUIPO": (
                "x.id_equipo,e.codigo,e.nombre",
                f"JOIN {SCHEMA}.ESTACION_BASE e ON e.id_estacion=x.id_estacion",
            ),
            "SOLICITUD_ATENCION": (
                "x.id_solicitud,l.numero,c.nombre",
                f"JOIN {SCHEMA}.LINEA l ON l.id_linea=x.id_linea JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente",
            ),
        }
        if not rows or table not in joins:
            return labels
        ids = list(labels)
        columns, join = joins[table]
        with self.oracle() as conn, conn.cursor() as cur:
            for offset in range(0, len(ids), 900):
                binds = {f"v{i}": int(value) for i, value in enumerate(ids[offset : offset + 900])}
                cur.execute(
                    f"SELECT {columns} FROM {SCHEMA}.{table} x {join} WHERE x.{primary} IN ("
                    + ",".join(":" + key for key in binds)
                    + ")",
                    binds,
                )
                for key, *parts in cur:
                    if table == "CONTRATO":
                        parts = [
                            parts[0],
                            parts[1] + " " + parts[2],
                            parts[3],
                            ("Línea " + parts[4]) if parts[4] else "Sin línea asociada",
                        ]
                    elif table == "LINEA":
                        parts = [parts[0], parts[1] + " " + parts[2], parts[3]]
                    elif table == "SOLICITUD_ATENCION":
                        parts = ["Línea " + parts[0], parts[1]]
                    labels[str(key)] += " · " + " · ".join(str(part) for part in parts)
        return labels

    def choices_page(self, table, q, limit, selected, station=None):
        primary = next(iter(fields(table)))
        status = (
            ("id_estacion", station)
            if station is not None and table in ("ANTENA", "EQUIPO")
            else None
        )
        rows = self.list(table, q, limit=limit + 1, status=status)
        more = len(rows) > limit
        rows = rows[:limit]
        selected_row = next((row for row in rows if row[primary] == selected), None)
        if selected is not None and selected_row is None:
            selected_row = self.get(table, str(selected))
        all_rows = rows + ([selected_row] if selected_row and selected_row not in rows else [])
        labels = self.choice_labels(table, all_rows)
        matches = [(row[primary], labels[str(row[primary])]) for row in rows]
        selected_choice = (selected, labels[str(selected)]) if selected_row else None
        # choices conserva la selección para los clientes anteriores; matches solo contiene coincidencias.
        choices = (
            matches if not selected_row or selected_row in rows else [selected_choice] + matches
        )
        return {
            "choices": choices,
            "matches": matches,
            "selected_choice": selected_choice,
            "more": more,
            "limit": limit,
        }

    def matching_ids(self, table, query, limit=1000):
        primary = next(iter(fields(table)))
        clause, binds = self._query(table, query, None)
        with self.oracle() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT {primary} FROM {SCHEMA}.{table}"
                + clause
                + f" ORDER BY {primary} ASC FETCH NEXT :lim ROWS ONLY",
                {**binds, "lim": int(limit)},
            )
            return [row[0] for row in cur]

    def _query(self, name, query="", status=None):
        # Alias web para la cola de atención; conserva las reglas del servicio base.
        if name == "SOLICITUD_ATENCION" and status == ("estado", "PENDIENTE"):
            clause, binds = self._query(name, query, None)
            binds.update(pending_open="ABIERTA", pending_process="EN_PROCESO")
            return clause + (
                " AND " if clause else " WHERE "
            ) + "estado IN (:pending_open,:pending_process)", binds
        if name in ("ANTENA", "EQUIPO") and status and status[0] == "id_estacion":
            clause, binds = self._query(name, query, None)
            binds["station_id"] = int(status[1])
            return clause + (" AND " if clause else " WHERE ") + "id_estacion=:station_id", binds
        if not query.strip():
            return super()._query(name, query, status)
        base = super()._query(name, query, None)
        refs = self.reference_tables(name)
        if name in TABLES:
            clause, binds = base
            terms = [clause.removeprefix(" WHERE ")]
            for index, (key, target) in enumerate(refs.items()):
                alias = f"ref{index}"
                primary = next(iter(fields(target)))
                searchable = [
                    col for col, spec in fields(target).items() if spec["kind"] == "string"
                ]
                predicates = [f"INSTR(UPPER({alias}.{col}),UPPER(:q))>0" for col in searchable]
                if predicates:
                    terms.append(
                        f"EXISTS (SELECT 1 FROM {SCHEMA}.{target} {alias} WHERE {alias}.{primary}={name}.{key} AND ("
                        + " OR ".join(predicates)
                        + "))"
                    )
            clause = " WHERE (" + " OR ".join(terms) + ")"
            if status:
                condition, extra = super()._query(name, "", status)
                clause += " AND " + condition.removeprefix(" WHERE ")
                binds.update(extra)
            return clause, binds
        terms = [base]
        for key, target in refs.items():
            ids = self.matching_ids(target, query, 1000)
            if ids:
                terms.append({key: {"$in": ids}})
        condition = {"$or": terms} if len(terms) > 1 else base
        if status:
            condition = {"$and": [condition, super()._query(name, "", status)]}
        return condition

    def dashboard(self):
        result = super().dashboard()
        labels = self.reference_labels("SOLICITUD_ATENCION", result["recent"]).get("id_linea", {})
        for row in result["recent"]:
            text = labels.get(str(row.get("id_linea")))
            row["numero_linea"] = text.split(" · ", 1)[0] if text else None
        return result

    def reference_labels(self, name, rows):
        result = {}
        with self.oracle() as conn, conn.cursor() as cur:
            for key, target in self.reference_tables(name).items():
                values = []
                for row in rows:
                    value = row
                    for part in key.split("."):
                        value = value.get(part) if isinstance(value, dict) else None
                    values.extend(value if isinstance(value, list) else [value])
                ids = sorted(
                    {
                        int(value)
                        for value in values
                        if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
                    }
                )
                if not ids:
                    continue
                cols = list(fields(target))
                records = []
                for offset in range(0, len(ids), 900):
                    binds = {f"v{i}": value for i, value in enumerate(ids[offset : offset + 900])}
                    cur.execute(
                        f"SELECT {','.join(cols)} FROM {SCHEMA}.{target} WHERE {cols[0]} IN ("
                        + ",".join(":" + k for k in binds)
                        + ")",
                        binds,
                    )
                    records.extend(dict(zip(cols, row)) for row in cur.fetchall())
                result[key] = self.choice_labels(target, records)
        return result
