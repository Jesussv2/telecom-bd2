"""Validación del contenido conocido sin borrar metadatos documentales adicionales."""

import json
from datetime import datetime
from decimal import Decimal
from app.service import parse_date
from app.numbers import decimal_value


def node_errors(value, spec, path, errors, required=False):
    kinds = spec.get("bsonType", [])
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if value is None or value == "" or isinstance(value, str) and not value.strip():
        if required or spec.get("minLength", 0):
            errors[path] = "Este campo es obligatorio."
        elif value is not None:
            errors[path] = "Escribe un valor del tipo indicado."
        return
    if "object" in kinds:
        if not isinstance(value, dict) or set(value) in (
            {"$numberDecimal"},
            {"$numberLong"},
            {"$numberDouble"},
        ):
            errors[path] = "Escribe un objeto JSON, entre llaves."
            return
        for key, child in spec.get("properties", {}).items():
            if key in value or key in spec.get("required", []):
                node_errors(
                    value.get(key), child, path + "." + key, errors, key in spec.get("required", [])
                )
    elif "array" in kinds:
        if not isinstance(value, list):
            errors[path] = "Escribe una lista de elementos."
            return
        for index, item in enumerate(value):
            node_errors(item, spec.get("items", {}), path + "." + str(index), errors, True)
    elif "date" in kinds:
        try:
            if not isinstance(value, (str, datetime)):
                raise ValueError()
            parse_date(value)
        except ValueError:
            errors[path] = "Escribe una fecha y hora válidas."
    elif "string" in kinds:
        if not isinstance(value, str):
            errors[path] = "Escribe un texto válido."
        elif spec.get("maxLength") and len(value) > spec["maxLength"]:
            errors[path] = f"Máximo {spec['maxLength']} caracteres."
    elif set(kinds) & {"int", "long", "double", "decimal"}:
        try:
            allowed = isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
            if isinstance(value, dict) and len(value) == 1:
                marker = {
                    "$numberLong": "long",
                    "$numberDouble": "double",
                    "$numberDecimal": "decimal",
                }.get(next(iter(value)))
                allowed = marker in kinds
                value = next(iter(value.values()))
            elif not set(kinds) & {"double", "decimal"}:
                allowed = type(value) is int
            if not allowed:
                raise ValueError()
            number = decimal_value(value)
            if not number.is_finite():
                raise ValueError()
            if not set(kinds) & {"double", "decimal"} and number != number.to_integral_value():
                raise ValueError()
            if (
                "minimum" in spec
                and number < Decimal(str(spec["minimum"]))
                or "maximum" in spec
                and number > Decimal(str(spec["maximum"]))
            ):
                errors[path] = "El valor está fuera del rango permitido."
        except (ValueError, TypeError, ArithmeticError):
            errors[path] = "Escribe un número válido del tipo indicado."
    if spec.get("enum") and value not in spec["enum"]:
        errors[path] = "Selecciona un valor de la lista."


def json_errors(value, spec, path, errors):
    if isinstance(value, str):
        try:
            value = json.loads(value, parse_float=Decimal)
        except (ValueError, TypeError):
            errors[path] = "Revisa el formato JSON."
            return
    node_errors(value, spec, path, errors, True)
