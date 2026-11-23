"""JSON exacto: cantidades como texto y decimales en JSON libre como Extended JSON."""
from datetime import datetime, timezone
from decimal import Decimal
import math
from bson import ObjectId
from bson.decimal128 import Decimal128
from app.metadata import mongo_schema

# Los campos con control propio (como acciones[].fecha) conservan su formato de formulario.
JSON_FIELDS = {
    'detalle': mongo_schema('eventos_red')['properties']['detalle'],
    'contexto': mongo_schema('logs_tecnicos')['properties']['contexto'],
    'acciones': mongo_schema('reportes_incidencia')['properties']['acciones'],
    'evidencias': mongo_schema('reportes_incidencia')['properties']['evidencias'],
}


def json_safe(value, opaque=False):
    return _json_safe(value, {} if opaque else None)


def _json_safe(value, spec):
    opaque = spec is not None
    if isinstance(value, dict):
        properties = spec.get('properties', {}) if opaque else JSON_FIELDS
        child_default = {} if opaque else None
        return {str(key): _json_safe(item, properties.get(key, child_default))
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        child_spec = spec.get('items', {}) if opaque else None
        return [_json_safe(item, child_spec) for item in value]
    if isinstance(value, Decimal128):
        return {'$numberDecimal': str(value)} if opaque else str(value)
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        text=str(Decimal(str(value)))
        return {'$numberDouble':text} if opaque else text
    if isinstance(value, int) and not isinstance(value, bool) and abs(value) > 9007199254740991:
        return {'$numberLong':str(value)} if opaque else str(value)
    if isinstance(value, datetime):
        iso = (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()
        return {'$date': iso} if opaque and spec.get('bsonType') != 'date' else iso
    if isinstance(value, ObjectId):
        return {'$oid': str(value)} if opaque else str(value)
    return value
