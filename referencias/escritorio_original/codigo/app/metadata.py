"""Campos y etiquetas compartidos por interfaz y capa de negocio."""
import re
from datetime import datetime, timezone, timedelta
from scripts.modelo_telecom import TABLES, COLLECTIONS

LIMA=timezone(timedelta(hours=-5), 'America/Lima')
LABELS={'CLIENTE':'Clientes','PLAN_SERVICIO':'Planes','CONTRATO':'Contratos','LINEA':'Líneas','PAGO':'Pagos','SOLICITUD_ATENCION':'Solicitudes de atención','ESTACION_BASE':'Estaciones base','ANTENA':'Antenas','EQUIPO':'Equipos','consumos_servicio':'Consumo de servicios','mediciones_senal':'Calidad de señal','registros_conexion':'Conexiones','eventos_red':'Eventos de red','logs_tecnicos':'Logs técnicos','reportes_incidencia':'Informes de incidencias'}
GROUPS={'Clientes y servicios':['CLIENTE','PLAN_SERVICIO','CONTRATO','LINEA'], 'Pagos y atención':['PAGO','SOLICITUD_ATENCION'], 'Infraestructura':['ESTACION_BASE','ANTENA','EQUIPO'], 'Monitoreo':['consumos_servicio','mediciones_senal','registros_conexion','eventos_red','logs_tecnicos','reportes_incidencia']}
DISPLAY={'id':'ID','id_cliente':'Cliente','id_plan':'Plan','id_contrato':'Contrato','id_linea':'Línea','id_estacion':'Estación','id_antena':'Antena','id_equipo':'Equipo','id_solicitud':'Solicitud','cargo_mensual':'Cargo mensual (S/)','precio_pactado':'Precio pactado (S/)','monto':'Monto (S/)','datos_mb':'Datos (MB)','banda_mhz':'Banda (MHz)','rsrp_dbm':'RSRP (dBm)','rsrq_db':'RSRQ (dB)','sinr_db':'SINR (dB)'}
def label(name): return DISPLAY.get(name,name.replace('_',' ').capitalize())

def mongo_schema(name):
    schema=COLLECTIONS[name]['validator']
    return schema.get('$jsonSchema',schema.get('$and',[{}])[0].get('$jsonSchema'))

def fields(name):
    if name in TABLES:
        result={}
        for definition in TABLES[name]:
            if definition.startswith(('CHECK','CONSTRAINT')): continue
            key=definition.split()[0]
            dtype=definition.split()[1]
            enum=re.search(r"\bIN\s*\(([^)]+)\)",definition)
            ref=re.search(r'REFERENCES ([A-Z_]+)\((\w+)\)',definition)
            length=re.search(r'VARCHAR2\((\d+)\)',dtype)
            result[key]={'kind':'number' if dtype.startswith('NUMBER') else 'timestamp' if dtype=='TIMESTAMP' else 'date' if dtype=='DATE' else 'string','integer':dtype.startswith('NUMBER') and ',' not in dtype,'required':'NOT NULL' in definition or 'PRIMARY KEY' in definition,'enum':re.findall(r"'([^']+)'",enum.group(1)) if enum else None,'ref':ref.groups() if ref else None,'maxLength':int(length.group(1)) if length else None,'readonly':'PRIMARY KEY' in definition}
        return result
    schema=mongo_schema(name)
    result={}
    def flatten(props,prefix='',parent_required=True,required=()):
        for key,spec in props.items():
            if key=='_id': continue
            path=prefix+key; types=spec['bsonType']
            if types=='object' and spec.get('properties'):
                flatten(spec['properties'],path+'.',parent_required and key in required,spec.get('required',[]))
            else:
                kind='json' if types in ('object','array') else 'timestamp' if types=='date' else 'string' if types=='string' else 'number'
                result[path]={'kind':kind,'integer':types==['int','long'],'required':parent_required and key in required,'enum':spec.get('enum'),'spec':spec,'readonly':key=='version_esquema'}
    flatten(schema['properties'],required=schema['required'])
    return result

def present(value,kind=None):
    if value is None: return ''
    if isinstance(value,datetime):
        if kind=='date': return value.strftime('%Y-%m-%d')
        aware=value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
        return aware.astimezone(LIMA).strftime('%Y-%m-%d %H:%M:%S')
    return str(value)

def default_value(path,spec):
    if path=='version_esquema': return '1'
    if spec.get('enum'): return str(spec['enum'][0])
    if not spec['required'] and spec['kind']!='json': return ''
    if spec['kind']=='timestamp': return datetime.now(LIMA).strftime('%Y-%m-%d %H:%M:%S')
    if spec['kind']=='date': return datetime.now(LIMA).strftime('%Y-%m-%d')
    if spec['kind']=='json': return '[]' if spec['spec']['bsonType']=='array' else '{}'
    return ''
