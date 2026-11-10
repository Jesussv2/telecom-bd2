from datetime import datetime, timezone
from decimal import Decimal
from app.metadata import LIMA
from bson.decimal128 import Decimal128

def nested(data,path):
    for key in path.split('.'):
        if not isinstance(data,dict): return None
        data=data.get(key)
    return data

def json_default(value):
    if isinstance(value,datetime):
        return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value).astimezone(LIMA).isoformat()
    if isinstance(value,Decimal128): return {'$numberDecimal':str(value)}
    if isinstance(value,Decimal): return str(value)
    return str(value)
