"""JSON exacto: cantidades como texto y decimales en JSON libre como Extended JSON."""
from datetime import datetime, timezone
from decimal import Decimal
import math
from bson import ObjectId
from bson.decimal128 import Decimal128

# Estos campos son documentos/listas JSON editables, no controles numéricos.
JSON_FIELDS = {'detalle', 'contexto', 'acciones', 'evidencias'}


def json_safe(value, opaque=False):
    if isinstance(value, dict):
        return {str(key): json_safe(item, opaque or key in JSON_FIELDS) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item, opaque) for item in value]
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
        return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()
    if isinstance(value, ObjectId):
        return str(value)
    return value
