import json
from datetime import datetime, timezone
from decimal import Decimal
from app.metadata import LIMA, present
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

def display_value(path,value):
    if value is None or value=='': return '—'
    if path in ('monto','cargo_mensual','precio_pactado'): return f'S/ {float(value):,.2f}'
    if isinstance(value,(dict,list)): return json.dumps(value,ensure_ascii=False,default=json_default)
    if isinstance(value,datetime): return present(value,'date' if path in ('fecha_inicio','fecha_fin','fecha_instalacion') else None)
    if path in ('estado','prioridad','nivel','severidad','resultado','tipo','servicio','medio','categoria'):
        return str(value).replace('_',' ').capitalize()
    return str(value)
