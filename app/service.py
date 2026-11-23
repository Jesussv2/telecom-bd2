"""Acceso parametrizado y reglas de negocio compartidas por todos los formularios."""
from app.database import BUSINESS_SCHEMA as SCHEMA
import json
import math
import os
import threading
from datetime import datetime, timezone
from decimal import Decimal
from bson import ObjectId
import oracledb
from pymongo import MongoClient
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from app.metadata import fields, LIMA
from scripts.modelo_telecom import TABLES, COLLECTIONS
from app.errors import BusinessError
from app.documents import updated_document
from app import commercial
from app.numbers import bson_decimal, decimal_value

def user_message(exc):
    if isinstance(exc,(BusinessError,PermissionError)): return str(exc)
    if isinstance(exc,oracledb.Error):
        code=getattr(exc.args[0],'code',0)
        if code==41900: return 'La cuenta de consulta no tiene permiso para modificar datos.'
        return {1:'Ya existe un registro con ese documento, número o código.',1438:'Un número supera el rango o la cantidad de dígitos permitidos.',2290:'Revisa los estados, importes y fechas del formulario.',2291:'El registro relacionado no existe.',2292:'El registro tiene dependencias. Utiliza su estado para darlo de baja.',1400:'Completa todos los campos obligatorios.',1407:'Un campo obligatorio quedó vacío.',12899:'Un texto supera la longitud permitida.',1031:'La cuenta de consulta no tiene permiso para modificar datos.'}.get(code,f'No se pudo completar la operación en Oracle (código {code}). Revisa la conexión y vuelve a consultar.')
    code=getattr(exc,'code',None)
    if code==121: return 'El documento no cumple las reglas: revisa fechas, unidades y campos obligatorios.'
    if code==13: return 'La cuenta no tiene permiso para esta operación.'
    return 'No se pudo completar la operación. Comprueba que ambas bases estén iniciadas y vuelve a intentar.'

def parse_date(value,date_only=False,oracle=False):
    try:
        dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
    except (ValueError,TypeError):
        raise BusinessError('Fecha inválida. Usa AAAA-MM-DD o AAAA-MM-DD HH:MM:SS.') from None
    if date_only: return datetime(dt.year,dt.month,dt.day)
    if dt.tzinfo is None: dt=dt.replace(tzinfo=LIMA)
    dt=dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=None) if oracle else dt

def convert_nested(value,spec):
    kind=spec.get('bsonType')
    if not spec and isinstance(value,dict):
        if set(value)=={'$oid'} and isinstance(value['$oid'],str) and ObjectId.is_valid(value['$oid']):
            return ObjectId(value['$oid'])
        if set(value)=={'$date'} and isinstance(value['$date'],str):
            return parse_date(value['$date'])
    if isinstance(value,float) and not math.isfinite(value): raise ValueError()
    if isinstance(value,dict) and set(value)=={'$numberDecimal'}: return bson_decimal(value)
    if isinstance(value,dict) and set(value)=={'$numberLong'}:
        number=int(value['$numberLong'])
        if not -9223372036854775808<=number<=9223372036854775807: raise ValueError()
        return number
    if isinstance(value,dict) and set(value)=={'$numberDouble'}:
        number=float(value['$numberDouble'])
        if not math.isfinite(number): raise ValueError()
        return number
    if isinstance(kind,list) and 'decimal' in kind: return bson_decimal(value)
    if isinstance(value,Decimal): return bson_decimal(value)
    if kind=='date': return value if isinstance(value,datetime) else parse_date(value)
    if isinstance(value,list): return [convert_nested(v,spec.get('items',{})) for v in value]
    if isinstance(value,dict):
        return {k:convert_nested(v,spec.get('properties',{}).get(k,{})) for k,v in value.items()}
    return value

def decode(name,values):
    result={}
    for path,spec in fields(name).items():
        if spec.get('readonly'): continue
        value=values.get(path,'')
        if isinstance(value,str): value=value.strip()
        if value in ('',None):
            if spec['required']: raise BusinessError('Completa el campo '+path.replace('_',' ')+'.')
            if name in TABLES: result[path]=None
            continue
        kind=spec['kind']
        try:
            if kind=='number':
                value=decimal_value(value)
                if not value.is_finite(): raise ValueError()
                if spec['integer']:
                    if value!=value.to_integral_value(): raise ValueError()
                    value=int(value)
                elif name=='consumos_servicio' and path=='cantidad' and values.get('servicio')=='SMS':
                    if value!=value.to_integral_value() or not 0<=value<=9223372036854775807: raise ValueError()
                    value=int(value)
                elif name not in TABLES: value=bson_decimal(value)
            elif kind in ('date','timestamp'):
                value=parse_date(value,kind=='date',name in TABLES)
            elif kind=='json': value=convert_nested(json.loads(value,parse_float=Decimal) if isinstance(value,str) else value,spec['spec'])
        except (ValueError,TypeError,ArithmeticError):
            raise BusinessError('Valor inválido en '+path+'. Revisa el formato indicado.') from None
        if spec.get('enum') and value not in spec['enum']: raise BusinessError('Selecciona un valor permitido para '+path+'.')
        if spec.get('maxLength') and len(value)>spec['maxLength']: raise BusinessError('Texto demasiado largo en '+path+'.')
        target=result
        pieces=path.split('.')
        for piece in pieces[:-1]: target=target.setdefault(piece,{})
        target[pieces[-1]]=value
    if name not in TABLES: result['version_esquema']=1
    return result

class Service:
    def __init__(self,readonly=None):
        self.readonly=os.environ.get('TELECOM_READONLY')=='1' if readonly is None else readonly
        self.oracle_user=os.environ['ORACLE_USER']; self.oracle_password=os.environ['ORACLE_PASSWORD']; self.dsn=os.environ['ORACLE_DSN']
        self.mongo=MongoClient(host=os.environ['MONGO_HOST'],port=int(os.environ['MONGO_PORT']),username=os.environ['MONGO_USER'],password=os.environ['MONGO_PASSWORD'],authSource=os.environ['MONGO_AUTH_SOURCE'],serverSelectionTimeoutMS=5000,connectTimeoutMS=5000,socketTimeoutMS=10000,tz_aware=True)
        self.db=self.mongo[os.environ['MONGO_DB']]
        self.pool=None;self._pool_lock=threading.Lock();self._closed=False
    def close(self):
        self.mongo.close()
        with self._pool_lock:
            if self._closed:return
            self._closed=True
            if self.pool is not None:self.pool.close(force=True)
    def oracle(self):
        with self._pool_lock:
            if self._closed:raise RuntimeError('El servicio ya está cerrado.')
            if self.pool is None:
                self.pool=oracledb.create_pool(user=self.oracle_user,password=self.oracle_password,dsn=self.dsn,min=1,max=4,increment=1,getmode=oracledb.POOL_GETMODE_TIMEDWAIT,wait_timeout=5000,tcp_connect_timeout=5)
        conn=self.pool.acquire()
        conn.call_timeout=10000
        return conn
    def write_allowed(self):
        if self.readonly: raise PermissionError('Esta sesión es de consulta. Abre el acceso de operador para modificar datos.')
    @staticmethod
    def check_name(name):
        if name not in TABLES and name not in COLLECTIONS: raise BusinessError('Módulo no reconocido.')
    def _query(self,name,query='',status=None):
        self.check_name(name)
        if name in TABLES:
            binds={}; terms=[]
            if query.strip():
                matches=[]
                for key,spec in fields(name).items():
                    if spec['kind'] in ('number','string'): matches.append(f"INSTR(UPPER(TO_CHAR({key})),UPPER(:q))>0")
                terms.append('('+' OR '.join(matches)+')'); binds['q']=query.strip()
            if status:
                field,value=status
                if field not in fields(name) or value not in (fields(name)[field].get('enum') or []): raise BusinessError('Filtro no permitido.')
                terms.append(field+'=:status_value'); binds['status_value']=value
            return (' WHERE '+' AND '.join(terms) if terms else ''),binds
        import re
        condition={}
        if query.strip():
            q=query.strip(); conditions=[]
            digits = q.lstrip('0') or '0'
            number = int(digits) if digits.isdecimal() and len(digits) <= 19 else None
            for key,spec in fields(name).items():
                if spec['kind']=='string': conditions.append({key:{'$regex':re.escape(q),'$options':'i'}})
                elif spec['kind']=='number' and number is not None and number <= 2**63-1:
                    conditions.append({key:number})
            if ObjectId.is_valid(q): conditions.append({'_id':ObjectId(q)})
            condition={'$or':conditions} if conditions else {'_id':None}
        if status:
            field,value=status
            if field not in fields(name) or value not in (fields(name)[field].get('enum') or []): raise BusinessError('Filtro no permitido.')
            condition={'$and':[condition,{field:value}]} if condition else {field:value}
        return condition
    def list(self,name,query='',limit=300,offset=0,status=None,sort=None,descending=False):
        self.check_name(name)
        limit=max(1,min(int(limit),1001)); offset=max(0,int(offset))
        allowed=set(fields(name))|({'_id'} if name in COLLECTIONS else set())
        if sort is not None and sort not in allowed: raise BusinessError('Columna no permitida.')
        if name in TABLES:
            cols=list(fields(name)); clause,binds=self._query(name,query,status)
            sort=sort or cols[0]; order=sort+(' DESC' if descending else ' ASC')
            if sort!=cols[0]: order+=','+cols[0]+' ASC'
            with self.oracle() as conn, conn.cursor() as cur:
                cur.execute(f'SELECT {",".join(cols)} FROM {SCHEMA}.{name}'+clause+f' ORDER BY {order} OFFSET :page_offset ROWS FETCH NEXT :page_limit ROWS ONLY',{**binds,'page_offset':offset,'page_limit':limit})
                return [dict(zip(cols,row)) for row in cur]
        condition=self._query(name,query,status)
        sort=sort or '_id'; order=[(sort,-1 if descending or sort=='_id' else 1)]
        if sort!='_id': order.append(('_id',1))
        return list(self.db[name].find(condition).sort(order).skip(offset).limit(limit))
    def count(self,name,query='',status=None):
        if name in TABLES:
            clause,binds=self._query(name,query,status)
            with self.oracle() as conn,conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.{name}'+clause,binds)
                return cur.fetchone()[0]
        return self.db[name].count_documents(self._query(name,query,status))
    def dashboard(self):
        counts=self.overview()
        with self.oracle() as conn,conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.SOLICITUD_ATENCION WHERE estado IN ('ABIERTA','EN_PROCESO')")
            pending=cur.fetchone()[0]
        return {'counts':counts,'pending':pending,'critical':self.count('eventos_red',status=('severidad','CRITICA')),'recent':self.list('SOLICITUD_ATENCION',limit=5,sort='fecha_apertura',descending=True)}
    def choices(self,table):
        rows=self.list(table,limit=1000); pk=next(iter(fields(table)))
        return [(int(r[pk]), ' · '.join(str(r.get(k)) for k in ['nombre','numero','codigo','descripcion'] if r.get(k))[:75]) for r in rows]
    def _exists(self,cur,table,key,value,active=False):
        if not isinstance(value,int) or isinstance(value,bool) or value<1: raise BusinessError('Referencia inválida: '+key+'.')
        cols='estado' if active else key
        cur.execute(f'SELECT {cols} FROM {SCHEMA}.{table} WHERE {key}=:v',v=value)
        row=cur.fetchone()
        if not row: raise BusinessError('No existe '+key+'='+str(value)+'.')
        if active and row[0]!='ACTIVO': raise BusinessError('El cliente y el plan deben estar activos para contratar.')
    def validate(self,cur,name,data,key=None):
        if name in TABLES:
            for field,spec in fields(name).items():
                if spec.get('ref'):
                    table,pk=spec['ref']; self._exists(cur,table,pk,int(data[field]),name=='CONTRATO' and key is None)
            commercial.validate(cur,name,data,key)
            if name in ('ANTENA','EQUIPO') and key is not None:
                field=next(iter(fields(name)))
                if self.db.eventos_red.find_one({field:int(key),'id_estacion':{'$ne':data['id_estacion']}}):
                    raise BusinessError('El recurso tiene eventos históricos de otra estación. Conserva su ubicación y registra un recurso nuevo.')
            return
        for field,table in [('id_linea','LINEA'),('id_antena','ANTENA'),('id_equipo','EQUIPO'),('id_estacion','ESTACION_BASE'),('id_solicitud','SOLICITUD_ATENCION')]:
            if field in data: self._exists(cur,table,field,data[field])
        for field,table in [('id_antena','ANTENA'),('id_equipo','EQUIPO')]:
            for value in data.get('recursos',{}).get(field,[]): self._exists(cur,table,field,value)
        if name=='eventos_red':
            for field,table in [('id_antena','ANTENA'),('id_equipo','EQUIPO')]:
                if field in data:
                    cur.execute(f'SELECT id_estacion FROM {SCHEMA}.{table} WHERE {field}=:v',v=data[field])
                    if cur.fetchone()[0]!=data['id_estacion']: raise BusinessError('La antena o equipo no pertenece a la estación seleccionada.')
        if name=='reportes_incidencia':
            for evidence in data.get('evidencias',[]):
                from pathlib import PureWindowsPath
                path=evidence.get('ruta',''); parsed=PureWindowsPath(path)
                if parsed.is_absolute() or parsed.drive or '..' in parsed.parts: raise BusinessError('Las evidencias deben usar rutas relativas dentro del proyecto.')
    def _insert(self,cur,name,data):
        pk=next(iter(fields(name))); out=cur.var(int)
        cur.execute(f'INSERT INTO {SCHEMA}.{name} ({",".join(data)}) VALUES ({",".join(":"+k for k in data)}) RETURNING {pk} INTO :result',dict(data,result=out))
        return int(out.getvalue()[0])
    def save(self,name,values,key=None):
        self.write_allowed(); self.check_name(name); data=decode(name,values)
        if name=='CONTRATO' and key is None and data['estado']=='ACTIVO': raise BusinessError('Utiliza «Alta de contrato y línea» para crear un contrato activo.')
        with self.oracle() as conn, conn.cursor() as cur:
            commercial.lock(cur,name,data,key)
            self.validate(cur,name,data,key)
            if name in TABLES:
                if key is None: key=self._insert(cur,name,data)
                else:
                    pk=next(iter(fields(name)))
                    cur.execute(f'UPDATE {SCHEMA}.{name} SET '+','.join(k+'=:'+k for k in data)+f' WHERE {pk}=:record_id',dict(data,record_id=int(key)))
                    if cur.rowcount!=1: raise BusinessError('El registro ya no existe. Actualiza el listado.')
                conn.commit(); return key
            # Bloquea las filas Oracle referenciadas en orden estable antes de escribir en MongoDB.
            refs = []
            for field, table in [
                ('id_linea', 'LINEA'),
                ('id_antena', 'ANTENA'),
                ('id_equipo', 'EQUIPO'),
                ('id_estacion', 'ESTACION_BASE'),
                ('id_solicitud', 'SOLICITUD_ATENCION'),
            ]:
                if field in data:
                    refs.append((table, field, int(data[field])))
            for field, table in [('id_antena', 'ANTENA'), ('id_equipo', 'EQUIPO')]:
                for value in data.get('recursos', {}).get(field, []):
                    refs.append((table, field, int(value)))
            for table, field, value in sorted(set(refs)):
                cur.execute(
                    f'SELECT {field} FROM {SCHEMA}.{table} WHERE {field}=:v FOR UPDATE WAIT 5',
                    v=value,
                )
                if cur.fetchone() is None:
                    raise BusinessError('El registro relacionado ya no existe. Revisa las referencias.')
            oid = ObjectId(str(key)) if key else ObjectId()
            data['_id'] = oid
            target = self.db.get_collection(name, write_concern=WriteConcern('majority'))
            if key:
                before = target.find_one({'_id': oid})
                if before is None:
                    raise BusinessError('El documento ya no existe. Actualiza el listado.')
                after = updated_document(name, before, data)
                if not target.replace_one({'_id': oid}, after).matched_count:
                    raise BusinessError('El documento ya no existe. Actualiza el listado.')
            else:
                target.insert_one(data)
            return oid
    def delete(self,name,key):
        self.write_allowed(); self.check_name(name)
        if name in TABLES:
            pk=next(iter(fields(name)))
            with self.oracle() as conn, conn.cursor() as cur:
                commercial.lock(cur,name,key=key)
                if name=='LINEA': commercial.ensure_line_can_leave(cur,key)
                mongo_refs={
                    'LINEA':[('consumos_servicio','id_linea'),('registros_conexion','id_linea')],
                    'ANTENA':[('mediciones_senal','id_antena'),('registros_conexion','id_antena'),('eventos_red','id_antena'),('reportes_incidencia','recursos.id_antena')],
                    'EQUIPO':[('eventos_red','id_equipo'),('logs_tecnicos','id_equipo'),('reportes_incidencia','recursos.id_equipo')],
                    'ESTACION_BASE':[('eventos_red','id_estacion')],
                    'SOLICITUD_ATENCION':[('reportes_incidencia','id_solicitud')],
                }
                for collection,path in mongo_refs.get(name,()):
                    if self.db.get_collection(collection,read_concern=ReadConcern('majority')).find_one({path:int(key)},{'_id':1}):
                        raise BusinessError('Hay registros de monitoreo asociados. Conserva el registro y cambia su estado.')
                cur.execute(f'DELETE FROM {SCHEMA}.{name} WHERE {pk}=:v',v=int(key))
                if cur.rowcount!=1: raise BusinessError('El registro ya no existe.')
                conn.commit()
        elif not self.db.get_collection(name,write_concern=WriteConcern('majority')).delete_one({'_id':ObjectId(str(key))}).deleted_count: raise BusinessError('El documento ya no existe.')
    def new_contract(self,contract,line):
        self.write_allowed(); c=decode('CONTRATO',contract)
        # La FK de la línea se asigna con el ID devuelto por Oracle.
        l=decode('LINEA',dict(line,id_contrato=1))
        with self.oracle() as conn, conn.cursor() as cur:
            commercial.lock(cur,'CONTRATO',c)
            self.validate(cur,'CONTRATO',c)
            cid=self._insert(cur,'CONTRATO',c)
            l['id_contrato']=cid
            self.validate(cur,'LINEA',l)
            lid=self._insert(cur,'LINEA',l)
            conn.commit()
            return cid,lid
    def overview(self):
        counts={}
        with self.oracle() as conn,conn.cursor() as cur:
            for table in TABLES:
                cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.{table}'); counts[table]=cur.fetchone()[0]
        counts.update({c:self.db[c].count_documents({}) for c in COLLECTIONS})
        return counts
    def dossier(self,line_id):
        with self.oracle() as conn,conn.cursor() as cur:
            cur.execute(f'SELECT c.nombre,l.numero,p.nombre,ct.precio_pactado,l.estado FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente JOIN {SCHEMA}.PLAN_SERVICIO p ON p.id_plan=ct.id_plan WHERE l.id_linea=:v',v=int(line_id))
            row=cur.fetchone()
            if not row: raise BusinessError('La línea no existe.')
            cur.execute(f'SELECT id_solicitud,codigo,estado FROM {SCHEMA}.SOLICITUD_ATENCION WHERE id_linea=:v',v=int(line_id)); requests=cur.fetchall()
        return {'cliente':row[0],'linea':row[1],'plan':row[2],'precio_pactado':row[3],'estado':row[4], 'consumo_por_servicio':list(self.db.consumos_servicio.aggregate([{'$match':{'id_linea':int(line_id)}},{'$group':{'_id':{'servicio':'$servicio','unidad':'$unidad'},'total':{'$sum':{'$toDecimal':'$cantidad'}}}}])), 'conexiones':list(self.db.registros_conexion.find({'id_linea':int(line_id)}).sort('inicio',-1).limit(20)), 'solicitudes':[dict(zip(['id','codigo','estado'],r)) for r in requests], 'informes':list(self.db.reportes_incidencia.find({'id_solicitud':{'$in':[int(r[0]) for r in requests]}}).sort('fecha',-1).limit(20))}
