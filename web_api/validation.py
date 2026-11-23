"""Reglas de entrada de la versión web; no verifican identidad ni asignación real."""

import ipaddress
import re
from decimal import Decimal
from app.errors import BusinessError
from app.metadata import fields, mongo_schema
from app.service import parse_date
from scripts.modelo_telecom import TABLES
from app.numbers import decimal_value, bson_decimal
from web_api.nested_validation import json_errors

SERVICE_UNITS = {"DATOS": "MB", "VOZ": "MIN", "SMS": "SMS"}

DOCUMENT_LENGTHS = {"DNI": 8, "CE": 9, "RUC": 11}
INTERNAL_CODE_TABLES = {
    "PLAN_SERVICIO",
    "ESTACION_BASE",
    "CONTRATO",
    "ANTENA",
    "SOLICITUD_ATENCION",
}
INPUT_RULES = {
    "CLIENTE": {
        "numero_documento": {
            "format": "documento_peru",
            "inputMode": "numeric",
            "placeholder": "Número de documento",
            "document_lengths": DOCUMENT_LENGTHS,
        },
        "telefono_contacto": {
            "format": "telefono_peru",
            "inputMode": "tel",
            "placeholder": "+51 970 000 001",
            "hint": "Celular peruano. Puedes escribir 9 dígitos o incluir +51.",
        },
        "correo": {
            "format": "email",
            "inputMode": "email",
            "placeholder": "nombre@dominio.pe",
            "hint": "Opcional. Escribe una dirección de correo completa.",
        },
    },
    "LINEA": {
        "numero": {
            "format": "telefono_peru",
            "inputMode": "tel",
            "placeholder": "980 000 001",
            "hint": "9 dígitos, comenzando en 9. También se admite +51.",
        },
        "iccid": {
            "format": "iccid",
            "inputMode": "numeric",
            "placeholder": "89510905729561789650",
            "hint": "Código único de la tarjeta SIM (19 a 20 dígitos).",
        },
    },
    "PAGO": {
        "periodo": {
            "format": "periodo_ym",
            "placeholder": "2026-11",
            "hint": "Mes facturado en formato AAAA-MM.",
        }
    },
    "ANTENA": {
        "banda_mhz": {
            "placeholder": "1800",
            "hint": "Frecuencia en MHz (ej. 1800 o 2600 en 4G; 3500 en 5G).",
        },
        "azimut": {
            "placeholder": "120",
            "hint": "Orientación en grados, de 0 a 359.99.",
        },
    },
    "consumos_servicio": {
        "origen": {
            "placeholder": "CORE_4G, CORE_5G, CENTRAL_VOZ o PLATAFORMA_SMSC",
            "hint": "Sistema o nodo que reportó el consumo.",
        }
    },
    "mediciones_senal": {
        "metricas.rsrp_dbm": {
            "placeholder": "-85",
            "hint": "Potencia recibida en dBm (referencia: -140 a -44).",
        },
        "metricas.rsrq_db": {
            "placeholder": "-9.5",
            "hint": "Calidad de señal en dB (referencia: -20 a -3).",
        },
        "metricas.sinr_db": {
            "placeholder": "18",
            "hint": "Relación señal/ruido en dB (referencia: -10 a 30).",
        },
    },
    "registros_conexion": {
        "ip_asignada": {
            "format": "ip",
            "placeholder": "192.0.2.15",
            "hint": "Opcional. Dirección IPv4 o IPv6 válida.",
        }
    },
    "logs_tecnicos": {
        "componente": {
            "placeholder": "supervisor-lim",
            "hint": "Módulo o servicio que generó el registro.",
        },
        "correlacion": {
            "placeholder": "PE-AT-2026-0001",
            "hint": "Opcional. Código de solicitud o evento asociado.",
        },
    },
}


class FormValidationError(ValueError):
    def __init__(self, errors, scope=None):
        self.errors = errors
        self.scope = scope
        super().__init__("Revisa los campos indicados antes de guardar.")


def normalize_phone(value, international=False):
    compact = re.sub(r"[\s()\-]", "", value)
    if compact.startswith("+51"):
        compact = compact[3:]
    elif compact.startswith("0051"):
        compact = compact[4:]
    elif compact.startswith("51") and len(compact) == 11:
        compact = compact[2:]
    if not re.fullmatch(r"9[0-9]{8}", compact):
        raise ValueError("Escribe un celular de 9 dígitos que comience en 9; puedes incluir +51.")
    return ("+51" if international else "") + compact


def normalize_email(value):
    if value.count("@") != 1:
        raise ValueError("Escribe un correo como nombre@dominio.pe.")
    local, domain = value.rsplit("@", 1)
    local_pattern = r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    parts = domain.split(".")
    label = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    if (
        len(local) > 64
        or not re.fullmatch(local_pattern, local)
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or len(parts) < 2
        or any(not re.fullmatch(label, part) for part in parts)
        or not re.fullmatch(r"[A-Za-z]{2,63}", parts[-1])
    ):
        raise ValueError("Escribe un correo como nombre@dominio.pe.")
    return local + "@" + domain.lower()


def _safe_dt(value, date_only=False):
    if value in (None, ""):
        return None
    try:
        return parse_date(value, date_only=date_only)
    except (BusinessError, ValueError, TypeError):
        return None


def _cross_field_errors(name, cleaned, errors):
    if name == "CONTRATO" and "fecha_fin" not in errors:
        start = _safe_dt(cleaned.get("fecha_inicio"), date_only=True)
        end = _safe_dt(cleaned.get("fecha_fin"), date_only=True)
        if start and end and end < start:
            errors["fecha_fin"] = "La fecha de fin no puede ser anterior al inicio."
    elif name == "SOLICITUD_ATENCION" and "fecha_cierre" not in errors:
        status = cleaned.get("estado")
        close_raw = cleaned.get("fecha_cierre")
        if status == "CERRADA":
            if close_raw in (None, ""):
                errors["fecha_cierre"] = (
                    "Indica la fecha de cierre cuando la solicitud está cerrada."
                )
            else:
                opened = _safe_dt(cleaned.get("fecha_apertura"))
                closed = _safe_dt(close_raw)
                if opened and closed and closed < opened:
                    errors["fecha_cierre"] = (
                        "La fecha de cierre no puede ser anterior a la apertura."
                    )
        elif status in ("ABIERTA", "EN_PROCESO") and close_raw not in (None, ""):
            errors["fecha_cierre"] = (
                "Deja vacía la fecha de cierre mientras la solicitud no esté cerrada."
            )
    elif name == "consumos_servicio" and "unidad" not in errors:
        service_kind = cleaned.get("servicio")
        expected_unit = SERVICE_UNITS.get(service_kind)
        if expected_unit and cleaned.get("unidad") and cleaned.get("unidad") != expected_unit:
            errors["unidad"] = f"Para {service_kind}, la unidad debe ser {expected_unit}."
    elif name == "registros_conexion":
        if "fin" not in errors:
            start = _safe_dt(cleaned.get("inicio"))
            end = _safe_dt(cleaned.get("fin"))
            if start and end and end < start:
                errors["fin"] = "La hora de fin no puede ser anterior al inicio."
        if (
            "motivo" not in errors
            and cleaned.get("resultado") in ("FALLIDA", "INTERRUMPIDA")
            and cleaned.get("motivo") in (None, "")
        ):
            errors["motivo"] = "Indica el motivo cuando la conexión no fue exitosa."
    elif name == "eventos_red" and "id_antena" not in errors:
        if cleaned.get("tipo") == "FALLO_ANTENA" and cleaned.get("id_antena") in (None, ""):
            errors["id_antena"] = "Selecciona la antena afectada para un fallo de antena."


def validate_form(name, values, scope=None):
    cleaned = dict(values)
    errors = {}
    for path, spec in fields(name).items():
        if spec.get("readonly"):
            continue
        value = cleaned.get(path)
        if isinstance(value, str):
            value = value.strip()
            if path == "nombre":
                value = re.sub(r"\s+", " ", value)
            cleaned[path] = value
        if value is None or value == "":
            if spec["required"]:
                errors[path] = "Este campo es obligatorio."
            continue
        if spec["kind"] == "string" and not isinstance(value, str):
            errors[path] = "Escribe un texto válido."
            continue
        if spec.get("maxLength") and isinstance(value, str) and len(value) > spec["maxLength"]:
            errors[path] = f"Máximo {spec['maxLength']} caracteres."
            continue
        if spec.get("enum") and value not in spec["enum"]:
            errors[path] = "Selecciona un valor de la lista."
            continue
        if spec["kind"] == "number":
            try:
                if isinstance(value, bool):
                    raise ValueError()
                number = decimal_value(value)
                if not number.is_finite() or (
                    spec.get("integer") and number != number.to_integral_value()
                ):
                    raise ValueError()
                if name not in TABLES and not spec.get("integer"):
                    bson_decimal(number)
                if (
                    name == "consumos_servicio"
                    and path == "cantidad"
                    and cleaned.get("servicio") == "SMS"
                    and (
                        number != number.to_integral_value()
                        or not 0 <= number <= 9223372036854775807
                    )
                ):
                    raise ValueError()
                rule_spec = spec.get("spec", {})
                out_of_range = (
                    ("minimum" in rule_spec and number < Decimal(str(rule_spec["minimum"])))
                    or (
                        "exclusiveMinimum" in rule_spec
                        and number <= Decimal(str(rule_spec["exclusiveMinimum"]))
                    )
                    or ("maximum" in rule_spec and number > Decimal(str(rule_spec["maximum"])))
                    or (
                        "exclusiveMaximum" in rule_spec
                        and number >= Decimal(str(rule_spec["exclusiveMaximum"]))
                    )
                    or ("maxAbs" in rule_spec and abs(number) > Decimal(str(rule_spec["maxAbs"])))
                )
                if out_of_range:
                    if name in TABLES and "minimum" in rule_spec and "maximum" in rule_spec:
                        errors[path] = (
                            f"Debe estar entre {rule_spec['minimum']} y {rule_spec['maximum']}."
                        )
                    elif (
                        name in TABLES
                        and "minimum" in rule_spec
                        and "exclusiveMaximum" in rule_spec
                    ):
                        errors[path] = (
                            f"Debe ser mayor o igual a {rule_spec['minimum']} y menor que "
                            f"{rule_spec['exclusiveMaximum']}."
                        )
                    elif (
                        name in TABLES
                        and "exclusiveMinimum" in rule_spec
                        and "maximum" in rule_spec
                    ):
                        errors[path] = (
                            f"Debe ser mayor que {rule_spec['exclusiveMinimum']} y menor o igual "
                            f"a {rule_spec['maximum']}."
                        )
                    else:
                        errors[path] = "El valor está fuera del rango permitido."
            except (ValueError, ArithmeticError):
                errors[path] = (
                    "Escribe un número finito representable exactamente; para SMS usa un entero válido."
                )
        if spec["kind"] == "json":
            json_errors(value, spec["spec"], path, errors)
        rule = INPUT_RULES.get(name, {}).get(path, {}).get("format")
        try:
            if rule == "documento_peru":
                kind = cleaned.get("tipo_documento")
                size = DOCUMENT_LENGTHS.get(kind)
                if size and not re.fullmatch("[0-9]{" + str(size) + "}", value):
                    raise ValueError(
                        f"El {kind} debe contener exactamente {size} dígitos, sin espacios ni letras."
                    )
            elif rule == "telefono_peru":
                cleaned[path] = normalize_phone(value, international=name == "CLIENTE")
            elif rule == "email":
                cleaned[path] = normalize_email(value)
            elif rule == "periodo_ym":
                if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value):
                    raise ValueError("Usa el formato AAAA-MM, por ejemplo 2026-11.")
            elif rule == "iccid":
                compact = re.sub(r"[\s\-]", "", value)
                if not re.fullmatch(r"[0-9]{19,20}", compact):
                    raise ValueError("El ICCID debe contener entre 19 y 20 dígitos.")
                cleaned[path] = compact
            elif rule == "ip":
                try:
                    ipaddress.ip_address(value)
                except ValueError:
                    raise ValueError("Escribe una dirección IP válida (ej. 192.0.2.15).") from None
        except ValueError as exc:
            errors[path] = str(exc)
    _cross_field_errors(name, cleaned, errors)
    if name not in TABLES:
        for parent, spec in mongo_schema(name).get("properties", {}).items():
            if spec.get("bsonType") != "object" or not spec.get("properties"):
                continue
            keys = [parent + "." + key for key in spec["properties"]]
            if any(cleaned.get(key) not in (None, "") for key in keys):
                for child in spec.get("required", []):
                    key = parent + "." + child
                    if cleaned.get(key) in (None, ""):
                        errors[key] = "Completa este campo del grupo o deja todo el grupo vacío."
    if errors:
        raise FormValidationError(errors, scope)
    return cleaned
