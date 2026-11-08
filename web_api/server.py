"""API local autenticada. Reutiliza las reglas sin modificar la app de escritorio."""
from app.database import BUSINESS_SCHEMA as SCHEMA
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from bson import ObjectId
import oracledb
from pymongo import MongoClient
from fastapi import FastAPI,Request,Response,HTTPException,Depends,Query
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel,Field,ConfigDict,StrictInt
from app.service import Service,BusinessError,user_message
from app.serialization import json_safe as safe
from app.metadata import GROUPS,LABELS,fields,label,mongo_schema
from app.presentation import COLUMNS,SECTIONS,SINGULAR,creation_title,filter_field
from scripts.modelo_telecom import TABLES,COLLECTIONS
from web_api.validation import FormValidationError,INPUT_RULES,validate_form
from web_api import geography,reports,report_export,changes,audit,identity,integrity

ROOT=Path(__file__).resolve().parents[1]
ORIGINS={'http://127.0.0.1:8770','http://localhost:8770','http://127.0.0.1:5173','http://localhost:5173'}
COOKIE='telecom_session'

class WebService(Service):
    def __init__(self,config,readonly=False):
        self.readonly=readonly
        self.oracle_user=config['oracle_user']; self.oracle_password=config['oracle_password']; self.dsn=config['oracle_dsn']
        self.mongo=MongoClient(config['mongo_host'],int(config['mongo_port']),username=config['mongo_user'],password=config['mongo_password'],authSource=config['mongo_auth_source'],serverSelectionTimeoutMS=5000,connectTimeoutMS=5000,socketTimeoutMS=10000,tz_aware=True)
        self.db=self.mongo[config['mongo_db']]
        self.pool=oracledb.create_pool(user=self.oracle_user,password=self.oracle_password,dsn=self.dsn,min=1,max=8,increment=1,getmode=oracledb.POOL_GETMODE_TIMEDWAIT,wait_timeout=5000,tcp_connect_timeout=5)
    def oracle(self):
        conn=self.pool.acquire();conn.call_timeout=10000;return conn
    def close(self):
        self.mongo.close();self.pool.close(force=True)
    def get(self,name,key):
        self.check_name(name)
        if name in TABLES:
            with self.oracle() as conn,conn.cursor() as cur:
                return changes.oracle_record(cur,name,key)
        return self.db[name].find_one({'_id':ObjectId(key)})
    def line_search(self,q='',page=0):
        with self.oracle() as conn,conn.cursor() as cur:
            cur.execute(f'SELECT l.id_linea,l.numero,c.nombre,c.tipo_documento,c.numero_documento,p.nombre,l.estado FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente JOIN {SCHEMA}.PLAN_SERVICIO p ON p.id_plan=ct.id_plan WHERE (:q IS NULL OR INSTR(l.numero,:q)>0 OR INSTR(UPPER(c.nombre),UPPER(:q))>0 OR INSTR(c.numero_documento,:q)>0) ORDER BY l.numero,l.id_linea OFFSET :offset ROWS FETCH NEXT 16 ROWS ONLY',q=q.strip() or None,offset=page*15)
            rows=cur.fetchall()
        return {'rows':[dict(zip(['id','numero','cliente','tipo_documento','documento','plan','estado'],r)) for r in rows[:15]],'more':len(rows)>15}
    def dossier(self,line_id):
        result=super().dossier(line_id)
        with self.oracle() as conn,conn.cursor() as cur:
            cur.execute(f'SELECT c.tipo_documento,c.numero_documento,ct.codigo,ct.estado,ct.fecha_inicio,ct.fecha_fin FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente WHERE l.id_linea=:id',id=line_id)
            result.update(zip(['tipo_documento','documento','contrato','estado_contrato','fecha_inicio','fecha_fin'],cur.fetchone()))
            cur.execute(f'SELECT p.numero_operacion,p.fecha_pago,p.periodo,p.monto,p.estado FROM {SCHEMA}.PAGO p JOIN {SCHEMA}.LINEA l ON l.id_contrato=p.id_contrato WHERE l.id_linea=:id ORDER BY p.fecha_pago DESC,p.id_pago DESC FETCH NEXT 20 ROWS ONLY',id=line_id)
            result['pagos']=[dict(zip(['operacion','fecha_pago','periodo','monto','estado'],r)) for r in cur.fetchall()]
            ids=sorted({r['id_antena'] for r in result['conexiones']})
            antennas={}
            if ids:
                binds={f'a{i}':v for i,v in enumerate(ids)}
                cur.execute(f'SELECT id_antena,codigo FROM {SCHEMA}.ANTENA WHERE id_antena IN ('+','.join(':'+k for k in binds)+')',binds)
                antennas=dict(cur.fetchall())
            for row in result['conexiones']:row['antena']=antennas.get(row['id_antena'],'Antena no disponible')
        return result
    def check_unique(self,name,values,key=None,scope=None):
        checks={'CLIENTE':('numero_documento',('tipo_documento','numero_documento')),'LINEA':('numero',('numero',))}
        if name not in checks: return
        field,keys=checks[name]; primary=next(iter(fields(name)))
        where=' AND '.join(k+'=:'+k for k in keys); binds={k:values[k] for k in keys}
        if key is not None: where+=f' AND {primary}<>:record_key'; binds['record_key']=int(key)
        with self.oracle() as conn,conn.cursor() as cur:
            cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.{name} WHERE '+where,binds)
            if cur.fetchone()[0]:
                raise FormValidationError({field:'Ya existe un cliente con este tipo y número de documento.' if name=='CLIENTE' else 'Esta línea ya está registrada.'},scope)
    def save(self,name,values,key=None,expected=None,actor='sistema',request_id=None):
        self.write_allowed(); self.check_name(name)
        if name=='ESTACION_BASE':
            place=geography.location(values)
            cleaned=validate_form(name,dict(values,distrito=place['distrito']))
            cleaned.update({field:values[field] for field in geography.VIRTUAL})
        else: cleaned=validate_form(name,values)
        self.check_unique(name,cleaned,key)
        return changes.save(self,name,cleaned,key,expected,actor,request_id)
    def delete(self,name,key,expected=None,actor='sistema',request_id=None):
        self.write_allowed(); self.check_name(name)
        return changes.delete(self,name,key,expected,actor,request_id)
    def list(self,name,*args,**kwargs):
        rows=super().list(name,*args,**kwargs)
        return geography.decorate(self,rows) if name=='ESTACION_BASE' else rows
    def new_contract(self,contract,line,actor='sistema',request_id=None):
        self.write_allowed()
        c=validate_form('CONTRATO',contract,'contract')
        l=validate_form('LINEA',dict(line,id_contrato=1),'line'); self.check_unique('LINEA',l,scope='line')
        return changes.contract(self,c,l,actor,request_id or str(uuid.uuid4()))
    @staticmethod
    def reference_tables(name):
        inferred={next(iter(fields(t))):t for t in TABLES}; result={}
        for key,spec in fields(name).items():
            if spec.get('readonly'): continue
            target=spec.get('ref')
            if target: result[key]=target[0]
            elif key.split('.')[-1] in inferred: result[key]=inferred[key.split('.')[-1]]
        return result
    @staticmethod
    def choice_label(table,row):
        if table=='CLIENTE': return f"{row['nombre']} · {row['tipo_documento']} {row['numero_documento']}"
        if table=='PLAN_SERVICIO': return f"{row['nombre']} · S/ {row['cargo_mensual']:.2f}"
        if table=='ESTACION_BASE': return f"{row['nombre']} · {row['distrito']}"
        return ' · '.join(str(row[k]) for k in ['nombre','numero','codigo','numero_serie','modelo'] if row.get(k))[:180]
    def reference_choices(self,table,q='',limit=50,selected=None):
        rows=self.list(table,q,limit=limit); primary=next(iter(fields(table)))
        if selected is not None and not any(r[primary]==selected for r in rows):
            row=self.get(table,str(selected))
            if row: rows.insert(0,row)
        labels=self.choice_labels(table,rows)
        return [(r[primary],labels[str(r[primary])]) for r in rows]
    def choice_labels(self,table,rows):
        """Etiquetas de negocio por lote; nunca una consulta por cada opción."""
        primary=next(iter(fields(table)))
        labels={str(row[primary]):self.choice_label(table,row) for row in rows}
        joins={
            'CONTRATO':('x.id_contrato,c.nombre,c.tipo_documento,c.numero_documento,p.nombre,l.numero',f'JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=x.id_cliente JOIN {SCHEMA}.PLAN_SERVICIO p ON p.id_plan=x.id_plan LEFT JOIN {SCHEMA}.LINEA l ON l.id_contrato=x.id_contrato'),
            'LINEA':('x.id_linea,c.nombre,c.tipo_documento,c.numero_documento,ct.codigo',f'JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=x.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente'),
            'ANTENA':('x.id_antena,e.codigo,e.nombre',f'JOIN {SCHEMA}.ESTACION_BASE e ON e.id_estacion=x.id_estacion'),
            'EQUIPO':('x.id_equipo,e.codigo,e.nombre',f'JOIN {SCHEMA}.ESTACION_BASE e ON e.id_estacion=x.id_estacion'),
            'SOLICITUD_ATENCION':('x.id_solicitud,l.numero,c.nombre',f'JOIN {SCHEMA}.LINEA l ON l.id_linea=x.id_linea JOIN {SCHEMA}.CONTRATO ct ON ct.id_contrato=l.id_contrato JOIN {SCHEMA}.CLIENTE c ON c.id_cliente=ct.id_cliente'),
        }
        if not rows or table not in joins:return labels
        ids=list(labels);columns,join=joins[table]
        with self.oracle() as conn,conn.cursor() as cur:
            for offset in range(0,len(ids),900):
                binds={f'v{i}':int(value) for i,value in enumerate(ids[offset:offset+900])}
                cur.execute(f'SELECT {columns} FROM {SCHEMA}.{table} x {join} WHERE x.{primary} IN ('+','.join(':'+key for key in binds)+')',binds)
                for key,*parts in cur:
                    if table=='CONTRATO':parts=[parts[0],parts[1]+' '+parts[2],parts[3],('Línea '+parts[4]) if parts[4] else 'Sin línea asociada']
                    elif table=='LINEA':parts=[parts[0],parts[1]+' '+parts[2],parts[3]]
                    elif table=='SOLICITUD_ATENCION':parts=['Línea '+parts[0],parts[1]]
                    labels[str(key)]+=' · '+' · '.join(str(part) for part in parts)
        return labels
    def choices_page(self,table,q,limit,selected):
        primary=next(iter(fields(table)))
        rows=self.list(table,q,limit=limit+1);more=len(rows)>limit;rows=rows[:limit]
        selected_row=next((row for row in rows if row[primary]==selected),None)
        if selected is not None and selected_row is None:selected_row=self.get(table,str(selected))
        all_rows=rows+([selected_row] if selected_row and selected_row not in rows else [])
        labels=self.choice_labels(table,all_rows)
        matches=[(row[primary],labels[str(row[primary])]) for row in rows]
        selected_choice=(selected,labels[str(selected)]) if selected_row else None
        # choices conserva la selección para los clientes anteriores; matches solo contiene coincidencias.
        choices=matches if not selected_row or selected_row in rows else [selected_choice]+matches
        return {'choices':choices,'matches':matches,'selected_choice':selected_choice,'more':more,'limit':limit}
    def _query(self,name,query='',status=None):
        # Alias web para la cola de atención; conserva las reglas del escritorio.
        if name=='SOLICITUD_ATENCION' and status==('estado','PENDIENTE'):
            clause,binds=self._query(name,query,None)
            binds.update(pending_open='ABIERTA',pending_process='EN_PROCESO')
            return clause+(' AND ' if clause else ' WHERE ')+ 'estado IN (:pending_open,:pending_process)',binds
        if not query.strip(): return super()._query(name,query,status)
        base=super()._query(name,query,None)
        refs=self.reference_tables(name)
        if name in TABLES:
            clause,binds=base; terms=[clause.removeprefix(' WHERE ')]
            for index,(key,target) in enumerate(refs.items()):
                alias=f'ref{index}'; primary=next(iter(fields(target)))
                searchable=[col for col,spec in fields(target).items() if spec['kind']=='string']
                predicates=[f'INSTR(UPPER({alias}.{col}),UPPER(:q))>0' for col in searchable]
                if predicates:
                    terms.append(f'EXISTS (SELECT 1 FROM {SCHEMA}.{target} {alias} WHERE {alias}.{primary}={name}.{key} AND ('+' OR '.join(predicates)+'))')
            clause=' WHERE ('+' OR '.join(terms)+')'
            if status:
                condition,extra=super()._query(name,'',status)
                clause+=' AND '+condition.removeprefix(' WHERE '); binds.update(extra)
            return clause,binds
        terms=[base]
        for key,target in refs.items():
            ids=[key_ for key_,text in self.reference_choices(target,query,1000)]
            if ids: terms.append({key:{'$in':ids}})
        condition={'$or':terms} if len(terms)>1 else base
        if status: condition={'$and':[condition,super()._query(name,'',status)]}
        return condition
    def dashboard(self):
        result=super().dashboard()
        labels=self.reference_labels('SOLICITUD_ATENCION',result['recent']).get('id_linea',{})
        for row in result['recent']:
            text=labels.get(str(row.get('id_linea')))
            row['numero_linea']=text.split(' · ',1)[0] if text else None
        return result
    def reference_labels(self,name,rows):
        result={}
        with self.oracle() as conn,conn.cursor() as cur:
            for key,target in self.reference_tables(name).items():
                values=[]
                for row in rows:
                    value=row
                    for part in key.split('.'):value=value.get(part) if isinstance(value,dict) else None
                    values.extend(value if isinstance(value,list) else [value])
                ids=sorted({int(value) for value in values if isinstance(value,(int,float,Decimal)) and not isinstance(value,bool)})
                if not ids: continue
                cols=list(fields(target)); binds={f'v{i}':value for i,value in enumerate(ids)}
                cur.execute(f'SELECT {",".join(cols)} FROM {SCHEMA}.{target} WHERE {cols[0]} IN ('+','.join(':'+k for k in binds)+')',binds)
                records=[dict(zip(cols,row)) for row in cur.fetchall()]
                result[key]=self.choice_labels(target,records)
        return result

class Login(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=1,max_length=60)
    password:str=Field(min_length=1,max_length=200)
class Values(BaseModel):
    model_config=ConfigDict(extra='forbid')
    values:dict[str,Any]
class Contract(BaseModel):
    model_config=ConfigDict(extra='forbid')
    contract:dict[str,Any]
    line:dict[str,Any]

class UserCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=3,max_length=60)
    display:str=Field(min_length=2,max_length=120)
    role:str=Field(pattern='^(operator|reader)$')
    admin:bool=False
    password:str=Field(min_length=12,max_length=200)
class UserUpdate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    display:str=Field(min_length=2,max_length=120)
    role:str=Field(pattern='^(operator|reader)$')
    admin:bool=False
    active:bool=True
class PasswordChange(BaseModel):
    model_config=ConfigDict(extra='forbid')
    current:str=Field(min_length=1,max_length=200)
    password:str=Field(min_length=12,max_length=200)
class PasswordReset(BaseModel):
    model_config=ConfigDict(extra='forbid')
    password:str=Field(min_length=12,max_length=200)
class Repair(BaseModel):
    model_config=ConfigDict(extra='forbid')
    collection:str
    key:str=Field(pattern='^[a-f0-9]{24}$')
    replacements:dict[str,StrictInt]
    reason:str=Field(min_length=10,max_length=300)

def create_app(login_config=None,services=None,state=None):
    users=login_config if login_config is not None else json.loads(os.environ['WEB_LOGIN_CONFIG'])
    supplied=services is not None
    owned_state=state is None
    state=state or (identity.Store(test_path=':memory:') if supplied else identity.Store(json.loads(os.environ['WEB_AUTH_CONFIG'])))
    state.seed(users)
    if services is None:
        configs=json.loads(os.environ['WEB_DB_CONFIG'])
        services={role:WebService(config,readonly=role=='reader') for role,config in configs.items()}
    stop=threading.Event()
    def periodic():
        if stop.wait(30):return
        while not stop.is_set():
            try:integrity.run(services['reader'],state)
            except Exception:pass # El siguiente intervalo reintenta; nunca se detiene el servidor.
            if stop.wait(max(60,int(os.environ.get('WEB_INTEGRITY_INTERVAL','900')))):return
    @asynccontextmanager
    async def lifespan(app):
        worker=None
        if not supplied:
            worker=threading.Thread(target=periodic,name='telecom-integrity',daemon=True);worker.start()
        yield
        stop.set()
        if worker:
            # Se espera el trabajo acotado antes de cerrar sus conexiones.
            import asyncio
            await asyncio.to_thread(worker.join,30)
        if not supplied:
            for service in services.values(): service.close()
        if owned_state and not supplied:state.close()
    app=FastAPI(title='Telecom Operations API',version='2.0.0',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.state.identity=state
    @app.exception_handler(identity.IdentityError)
    async def identity_failure(request,exc):return JSONResponse({'detail':str(exc)},status_code=exc.status)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
    @app.middleware('http')
    async def headers(request,call_next):
        if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('origin') not in ORIGINS:
            return JSONResponse({'detail':'Origen no permitido.'},status_code=403)
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='same-origin'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'"
        if request.url.path.startswith('/api'): response.headers['Cache-Control']='no-store'
        return response
    @app.exception_handler(Exception)
    async def failure(request,exc):
        # Se evita devolver trazas, SQL o detalles de credenciales al navegador.
        if isinstance(exc,oracledb.Error) and getattr(exc.args[0],'code',None) in (54,60,30006):
            return JSONResponse({'detail':'El registro está siendo utilizado por otra operación. Espera unos segundos y vuelve a intentar.','code':'record_busy'},status_code=423)
        status=400 if isinstance(exc,(BusinessError,ValueError)) or getattr(exc,'code',None) in (121,11000) or isinstance(exc,oracledb.IntegrityError) else 503
        if isinstance(exc,PermissionError): status=403
        return JSONResponse({'detail':user_message(exc)},status_code=status)
    @app.exception_handler(FormValidationError)
    async def form_failure(request,exc):
        return JSONResponse({'detail':str(exc),'errors':exc.errors,'scope':exc.scope},status_code=422)
    @app.exception_handler(changes.Conflict)
    async def conflict(request,exc):
        return JSONResponse({'detail':str(exc),'code':'version_conflict'},status_code=409)
    @app.exception_handler(changes.VersionRequired)
    async def missing_version(request,exc):
        return JSONResponse({'detail':str(exc),'code':'version_required'},status_code=428)
    def precondition(request):
        value=request.headers.get('if-match','').strip().strip('"')
        if not value: raise changes.VersionRequired('Falta la versión del registro. Actualiza el listado y vuelve a abrirlo.')
        if not re.fullmatch('[0-9a-f]{64}',value): raise HTTPException(422,'La versión del registro no es válida.')
        return value
    def session(request:Request):
        token=request.cookies.get(COOKIE,'')
        entry=state.session(token)
        if request.method not in ('GET','HEAD') and not hmac.compare_digest(request.headers.get('x-csrf-token','').encode(),entry['csrf'].encode()): raise HTTPException(403,'Token de seguridad inválido. Actualiza la página.')
        if entry['must_change'] and request.url.path not in ('/api/auth/me','/api/auth/password','/api/auth/logout'):raise HTTPException(403,'Cambia tu contraseña inicial para continuar.')
        return entry
    def administrator(entry=Depends(session)):
        if not entry['admin']:raise HTTPException(403,'Esta acción requiere una cuenta administradora.')
        return entry
    def service(entry=Depends(session)): return services[entry['role']]
    def writer(entry=Depends(session)):
        if entry['role']!='operator': raise HTTPException(403,'Tu cuenta tiene permisos de consulta.')
        return services['operator']
    def entity(name):
        if name not in TABLES and name not in COLLECTIONS: raise HTTPException(404,'Módulo no encontrado.')
    def values(name,data):
        entity(name)
        unknown=set(data)-set(fields(name))-(set(geography.VIRTUAL) if name=='ESTACION_BASE' else set())
        if unknown: raise HTTPException(422,'El formulario contiene campos no permitidos.')
        return data
    @app.get('/api/health')
    def health(): return {'application':'telecom-web','status':'running','version':'2.0.0'}
    @app.post('/api/auth/login')
    def login(body:Login,request:Request,response:Response):
        token,user=state.login(body.username.strip().lower(),body.password,request.client.host if request.client else 'local')
        response.set_cookie(COOKIE,token,httponly=True,samesite='strict',secure=False,max_age=28800,path='/')
        return user
    @app.get('/api/auth/me')
    def me(entry=Depends(session)): return entry
    @app.post('/api/auth/logout')
    def logout(request:Request,response:Response,entry=Depends(session)):
        state.logout(request.cookies.get(COOKIE,''),entry['username'])
        response.delete_cookie(COOKIE,path='/'); return {'ok':True}
    @app.post('/api/auth/password')
    def password(body:PasswordChange,response:Response,entry=Depends(session)):
        state.password(entry['username'],body.password,entry['username'],body.current)
        response.delete_cookie(COOKIE,path='/');return {'ok':True}
    @app.get('/api/users')
    def users_list(entry=Depends(administrator)):return {'rows':state.users()}
    @app.post('/api/users',status_code=201)
    def user_create(body:UserCreate,entry=Depends(administrator)):
        return {'username':state.create_user(body.username,body.display,body.role,body.admin,body.password,entry['username'])}
    @app.put('/api/users/{username}')
    def user_update(username:str,body:UserUpdate,entry=Depends(administrator)):
        state.update_user(username,body.display,body.role,body.admin,body.active,entry['username']);return {'ok':True}
    @app.post('/api/users/{username}/password')
    def user_reset(username:str,body:PasswordReset,entry=Depends(administrator)):
        state.password(username,body.password,entry['username']);return {'ok':True}
    @app.get('/api/integrity')
    def integrity_history(entry=Depends(session)):return {'runs':state.runs(),'interval_seconds':max(60,int(os.environ.get('WEB_INTEGRITY_INTERVAL','900')))}
    @app.get('/api/performance')
    def performance(entry=Depends(session)):
        file=ROOT/'evidencias/rendimiento/resultado.json'
        if not file.exists():raise HTTPException(404,'Todavía no se registró una medición local.')
        return json.loads(file.read_text(encoding='utf-8'))
    @app.post('/api/integrity/run')
    def integrity_run(entry=Depends(administrator)):return integrity.run(services['reader'],state,entry['username'])
    @app.post('/api/integrity/repair')
    def integrity_repair(body:Repair,request:Request,entry=Depends(administrator)):
        if entry['role']!='operator':raise HTTPException(403,'La corrección requiere permisos de operador.')
        result=integrity.repair(services['operator'],body.collection,body.key,body.replacements,precondition(request),entry['username'],body.reason)
        with state.db(True) as run:state.event(run,entry['username'],'CORREGIR_REFERENCIAS',json.dumps(result,ensure_ascii=False))
        return result
    @app.get('/api/openapi')
    def spec(entry=Depends(session)): return app.openapi()
    @app.get('/api/meta')
    def metadata(entry=Depends(session)):
        result={}
        ref_tables={next(iter(fields(t))):t for t in TABLES}
        for name in list(TABLES)+list(COLLECTIONS):
            descriptors={}
            for key,spec in fields(name).items():
                descriptor=dict(spec,label=label(key),**INPUT_RULES.get(name,{}).get(key,{}))
                if key in ref_tables and not spec.get('readonly'): descriptor['ref']=[ref_tables[key],key]
                leaf=key.split('.')[-1]
                if spec['kind']=='json' and spec['spec'].get('bsonType')=='array' and leaf in ref_tables:
                    descriptor['item_ref']=[ref_tables[leaf],leaf]
                    descriptor['label']={'id_antena':'Antenas relacionadas','id_equipo':'Equipos relacionados'}.get(leaf,label(leaf))
                if name in COLLECTIONS and '.' in key:
                    parent,child=key.split('.',1);root=mongo_schema(name);group=root.get('properties',{}).get(parent,{})
                    if parent not in root.get('required',[]) and child in group.get('required',[]):descriptor['required_with_group']=parent
                descriptors[key]=descriptor
            if name=='ESTACION_BASE':
                descriptors['distrito']['readonly']=True
                descriptors.update(geography.VIRTUAL)
            result[name]={'label':LABELS[name],'singular':SINGULAR[name],'create_label':creation_title(name),'fields':descriptors,'columns':COLUMNS[name],'sections':SECTIONS.get(name,[]),'primary':next(iter(fields(name))) if name in TABLES else '_id','filter':filter_field(name),'storage':'Oracle' if name in TABLES else 'MongoDB'}
            result[name]['geography_filter']=name in geography.GEO_MODULES
            if name=='ESTACION_BASE': result[name]['columns']=['codigo','nombre','departamento','provincia','distrito','estado']
        return {'groups':GROUPS,'entities':result}
    @app.get('/api/dashboard')
    def dashboard(svc=Depends(service)): return safe(svc.dashboard())
    @app.get('/api/lines/search')
    def line_search(q:str=Query('',max_length=150),page:int=Query(0,ge=0,le=1000),svc=Depends(service)):return safe(svc.line_search(q,page))
    @app.get('/api/lines/{line_id}/dossier')
    def dossier(line_id:int,svc=Depends(service)): return safe(svc.dossier(line_id))
    @app.get('/api/geography')
    def geography_catalog(entry=Depends(session)):
        return {'rows':geography.catalog(),'source':json.loads((ROOT/'web_api/data/ubigeo_fuente.json').read_text(encoding='utf-8'))}
    @app.get('/api/report-options')
    def report_options(entry=Depends(session)):
        return {key:{'title':value['title'],'states':value['states'],'default':value['default'],'geography':key=='eventos'} for key,value in reports.CONFIG.items()}
    @app.get('/api/reports/{kind}')
    def report(kind:str,month:str=Query('',max_length=7),state:str|None=Query(None,max_length=20),geo:str=Query('',max_length=7),station:int|None=Query(None,ge=1),svc=Depends(service)):
        return safe(reports.build(svc,kind,month,state,geo,station))
    @app.get('/api/reports/{kind}/download')
    def download_report(kind:str,format:str=Query('csv',pattern='^(csv|pdf)$'),month:str=Query('',max_length=7),state:str|None=Query(None,max_length=20),geo:str=Query('',max_length=7),station:int|None=Query(None,ge=1),svc=Depends(service)):
        result=reports.build(svc,kind,month,state,geo,station)
        data=report_export.pdf_bytes(result) if format=='pdf' else report_export.csv_bytes(result)
        filename='telecom-'+kind+('-'+month if month else '-historial')+'.'+format
        return Response(content=data,media_type='application/pdf' if format=='pdf' else 'text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{filename}"'})
    @app.get('/api/choices/{name}')
    def choices(name:str,q:str=Query('',max_length=150),limit:int=Query(1000,ge=1,le=1000),selected:int|None=Query(None,ge=1),svc=Depends(service)):
        if name not in TABLES: raise HTTPException(404,'Referencia no encontrada.')
        return safe(svc.choices_page(name,q,limit,selected))
    @app.get('/api/audit')
    def audit_history(entity:str=Query('',max_length=40),record:str=Query('',max_length=80),action:str=Query('',max_length=10),user:str=Query('',max_length=100),page:int=Query(1,ge=1,le=1000),svc=Depends(service)):
        return safe(audit.page(svc,entity,record,action,user,page))
    @app.get('/api/audit/{engine}/{event_id}')
    def audit_detail(engine:str,event_id:str,svc=Depends(service)):
        row=audit.detail(svc,engine,event_id)
        if row is None: raise HTTPException(404,'El evento de auditoría no existe.')
        return safe(row)
    @app.get('/api/entities/{name}')
    def records(name:str,q:str=Query('',max_length=150),status:str|None=None,page:int=Query(1,ge=1),page_size:int=Query(25,ge=1,le=100),sort:str|None=None,desc:bool=False,geo:str=Query('',max_length=7),svc=Depends(service)):
        entity(name); field=filter_field(name); condition=(field,status) if status else None
        if geo: rows,total,page=geography.page(svc,name,q,condition,page_size,(page-1)*page_size,sort,desc,geo)
        else:
            total=svc.count(name,q,condition); page=min(page,max(1,(total+page_size-1)//page_size))
            rows=svc.list(name,q,page_size,(page-1)*page_size,condition,sort,desc)
        return {'rows':safe([changes.tagged(row) for row in rows]),'references':svc.reference_labels(name,rows),'total':total,'page':page,'page_size':page_size}
    @app.get('/api/entities/{name}/{key}')
    def record(name:str,key:str,response:Response,svc=Depends(service)):
        entity(name); row=svc.get(name,key)
        if row is None: raise HTTPException(404,'El registro ya no existe.')
        response.headers['ETag']='"'+changes.version(row)+'"'
        return safe(changes.tagged(row))
    @app.get('/api/entities/{name}/{key}/details')
    def record_details(name:str,key:str,svc=Depends(service)):
        entity(name);row=svc.get(name,key)
        if row is None:raise HTTPException(404,'El registro ya no existe.')
        return {'row':safe(changes.tagged(row)),'references':svc.reference_labels(name,[row])}
    @app.post('/api/entities/{name}',status_code=201)
    def create(name:str,body:Values,entry=Depends(session),svc=Depends(writer)):
        key=svc.save(name,values(name,body.values),actor=entry['username']); return {'id':safe(key)}
    @app.put('/api/entities/{name}/{key}')
    def update(name:str,key:str,body:Values,request:Request,entry=Depends(session),svc=Depends(writer)):
        svc.save(name,values(name,body.values),key,precondition(request),entry['username']); return {'id':key}
    @app.delete('/api/entities/{name}/{key}')
    def delete(name:str,key:str,request:Request,entry=Depends(session),svc=Depends(writer)):
        entity(name); svc.delete(name,key,precondition(request),entry['username']); return {'ok':True}
    @app.post('/api/contracts',status_code=201)
    def new_contract(body:Contract,entry=Depends(session),svc=Depends(writer)):
        contract=values('CONTRATO',body.contract); line=values('LINEA',body.line)
        cid,lid=svc.new_contract(contract,line,entry['username']); return {'id':cid,'line_id':lid}
    dist=ROOT/'web'/'dist'
    if (dist/'assets').exists(): app.mount('/assets',StaticFiles(directory=dist/'assets'),name='assets')
    @app.get('/')
    def index():
        if not (dist/'index.html').exists(): raise HTTPException(503,'Compila la interfaz web con npm run build.')
        return FileResponse(dist/'index.html')
    return app
