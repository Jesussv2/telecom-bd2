"""Carga HTTP actual y API aislada con datos sintéticos ampliados. No modifica negocio original."""
import argparse,copy,json,math,os,re,secrets,statistics,time,uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from pymongo import MongoClient
from scripts.modelo_telecom import TABLES,COLLECTIONS,fixture
from scripts.respaldos import oracle,mongo,oracle_snapshot,mongo_snapshot
from web_api.server import WebService,create_app
from web_api.identity import Store,SCHEMA

ROOT=Path(__file__).resolve().parents[1];ORIGIN={'origin':'http://127.0.0.1:8770'}

def measure(worker,concurrency,iterations):
 start=time.perf_counter()
 with ThreadPoolExecutor(concurrency) as pool:results=list(pool.map(worker,range(concurrency)))
 elapsed=time.perf_counter()-start;times=sorted(v for r in results for v in r['ms']);errors=sum(r['errors'] for r in results)
 return {'usuarios_simultaneos':concurrency,'peticiones':len(times),'errores':errors,'p50_ms':round(statistics.median(times),2),'p95_ms':round(times[max(0,math.ceil(len(times)*.95)-1)],2),'max_ms':round(max(times),2),'peticiones_por_segundo':round(len(times)/elapsed,2),'duracion_s':round(elapsed,2)}

def exercise(client,iterations):
 samples=[];errors=0
 paths=['/api/entities/CLIENTE?page_size=25&q=carga','/api/entities/consumos_servicio?page_size=25']
 for i in range(iterations):
  start=time.perf_counter()
  try:
   response=client.get(paths[i%2]);payload=response.json()
   if response.status_code!=200 or not isinstance(payload.get('rows'),list):errors+=1
  except Exception:errors+=1
  samples.append((time.perf_counter()-start)*1000)
 return {'ms':samples,'errors':errors}

class Cursor:
 def __init__(self,raw,schema):self.raw=raw;self.schema=schema
 def execute(self,sql,*args,**kwargs):self.raw.execute(sql.replace('TELECOM_OWNER.',self.schema+'.'),*args,**kwargs);return self
 def __getattr__(self,name):return getattr(self.raw,name)
 def __iter__(self):return iter(self.raw)
 def __enter__(self):return self
 def __exit__(self,*args):return self.raw.__exit__(*args)
class Connection:
 def __init__(self,raw,schema):self.raw=raw;self.schema=schema
 def cursor(self):return Cursor(self.raw.cursor(),self.schema)
 def __getattr__(self,name):return getattr(self.raw,name)
 def __enter__(self):return self
 def __exit__(self,*args):return self.raw.__exit__(*args)
class BenchmarkService(WebService):
 def __init__(self,config,schema):
  if not re.fullmatch('BD2_P_[A-F0-9]{12}',schema):raise ValueError('Destino de carga inválido')
  self.schema=schema;super().__init__(config,True)
 def oracle(self):return Connection(super().oracle(),self.schema)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--registros',type=int,default=10000);parser.add_argument('--iteraciones',type=int,default=20);args=parser.parse_args()
 if not 1000<=args.registros<=50000 or not 5<=args.iteraciones<=100:raise ValueError('Carga fuera del límite local permitido')
 tag=uuid.uuid4().hex[:12];schema='BD2_P_'+tag.upper();db_name='telecom_perf_'+tag;username='perf_'+tag;password=secrets.token_urlsafe(32)
 report={'fecha_utc':datetime.now(timezone.utc).isoformat(),'objetivo_local':{'p95_ms':1000,'errores':0},'alcance':'Lecturas paginadas y búsqueda de CLIENTE y consumos_servicio; 1, 5 y 10 usuarios. No representa escrituras, capacidad de producción ni todos los reportes.', 'actual':[],'ampliado':[]}
 users=json.loads(os.environ['WEB_LOGIN_CONFIG']);config=json.loads(os.environ['WEB_DB_CONFIG'])['reader'];created=False;svc=None;store=None;perf_users=[]
 with oracle() as conn:before_o=oracle_snapshot(conn,'TELECOM_OWNER')
 with mongo() as admin:before_m=mongo_snapshot(admin[config['mongo_db']])
 # HTTP real incluye socket y autenticación persistente del servidor actual.
 for concurrent in [1,5,10]:
  def actual(index):
   with httpx.Client(base_url='http://127.0.0.1:8770',timeout=30) as client:
    login=client.post('/api/auth/login',headers=ORIGIN,json={'username':'consulta','password':users['consulta']['password']});login.raise_for_status()
    result=exercise(client,args.iteraciones)
    client.post('/api/auth/logout',headers={**ORIGIN,'x-csrf-token':login.json()['csrf']});return result
  report['actual'].append(measure(actual,concurrent,args.iteraciones))
 try:
  with oracle(admin=True) as conn,conn.cursor() as cur:
   cur.execute(f'CREATE USER {schema} IDENTIFIED BY "{secrets.token_urlsafe(32)}" DEFAULT TABLESPACE USERS QUOTA 100M ON USERS ACCOUNT LOCK');created=True
   for name,definitions in TABLES.items():
    ddl=re.sub(r'REFERENCES ([A-Z_]+)\(',lambda m:'REFERENCES '+schema+'.'+m[1]+'(',','.join(definitions))
    cur.execute(f'CREATE TABLE {schema}.{name} ({ddl})')
    cur.execute(f'GRANT SELECT ON {schema}.{name} TO TELECOM_LECTOR')
   rows,docs=fixture()
   for name,records in rows.items():
    if name=='CLIENTE':
     records=[]
     for i in range(1,args.registros+1):
      row=list(rows[name][0]);row[0]=i;row[2]=str(98000000+i);row[3]=f'Cliente carga sintética {i} [DEMO]';row[4]=f'carga{i}@example.test';records.append(row)
    binds=','.join(':'+str(i+1) for i in range(len(records[0])))
    cur.executemany(f'INSERT INTO {schema}.{name} VALUES ({binds})',records)
   conn.commit()
  with mongo() as admin:
   db=admin[db_name];db.create_collection('__bd2_perf_marker');db['__bd2_perf_marker'].insert_one({'token':tag})
   for name,spec in COLLECTIONS.items():
    db.create_collection(name,validator=spec['validator'])
    for idx in spec.get('indexes',[]):
     db[name].create_index(idx)
    batch=[]
    for i in range(args.registros if name=='consumos_servicio' else 30):
     doc=copy.deepcopy(docs[name][i%30]);doc.pop('_id',None)
     if name=='consumos_servicio':doc['fecha']+=timedelta(seconds=i)
     batch.append(doc)
    db[name].insert_many(batch)
   db.command('createUser',username,pwd=password,roles=[{'role':'read','db':db_name}])
  perf_config=dict(config,mongo_db=db_name,mongo_user=username,mongo_password=password,mongo_auth_source=db_name)
  svc=BenchmarkService(perf_config,schema);store=Store(json.loads(os.environ['WEB_AUTH_CONFIG']))
  seeds={}
  for i in range(10):
   name=f'perf.{tag}.{i}';perf_users.append(name);seeds[name]={'display':f'Usuario sintético carga {i+1}','role':'reader','password':secrets.token_urlsafe(32)}
  app=create_app(seeds,{'reader':svc},store)
  for concurrent in [1,5,10]:
   def expanded(index):
    name=perf_users[index]
    with TestClient(app) as client:
     login=client.post('/api/auth/login',headers=ORIGIN,json={'username':name,'password':seeds[name]['password']});login.raise_for_status()
     result=exercise(client,args.iteraciones)
     client.post('/api/auth/logout',headers={**ORIGIN,'x-csrf-token':login.json()['csrf']});return result
   report['ampliado'].append(measure(expanded,concurrent,args.iteraciones))
  report['datos_ampliados']={'clientes_oracle':args.registros,'consumos_mongodb':args.registros,'otros_modulos':30,'autenticacion':'Oracle persistente, diez identidades sintéticas','transporte':'TestClient ASGI en proceso, sin coste TCP; no comparar directamente contra HTTP real','indices':'PK y UNIQUE Oracle; índices Mongo del modelo'}
 finally:
  if svc:svc.close()
  if store:store.close()
  with mongo() as admin:
   if re.fullmatch('telecom_perf_[a-f0-9]{12}',db_name) and admin[db_name]['__bd2_perf_marker'].find_one({'token':tag}):
    admin[db_name].command('dropAllUsersFromDatabase');admin.drop_database(db_name)
  with oracle(admin=True) as conn,conn.cursor() as cur:
   if created and re.fullmatch('BD2_P_[A-F0-9]{12}',schema):cur.execute(f'DROP USER {schema} CASCADE')
   for name in perf_users:
    if re.fullmatch(r'perf\.'+tag+r'\.\d',name):
     cur.execute(f'DELETE FROM {SCHEMA}.auth_sessions WHERE username=:name',name=name);cur.execute(f'DELETE FROM {SCHEMA}.auth_users WHERE username=:name',name=name)
   conn.commit()
  with oracle() as conn:after_o=oracle_snapshot(conn,'TELECOM_OWNER')
  with mongo() as admin:after_m=mongo_snapshot(admin[config['mongo_db']])
  report['origen_sin_cambios']=before_o==after_o and before_m==after_m
  report['destinos_temporales_eliminados']=True
  if not report['origen_sin_cambios']:raise RuntimeError('El origen cambió durante la medición; no publicar resultados como comparables')
 report['objetivo_cumplido']=all(r['errores']==0 and r['p95_ms']<=1000 for r in report['actual']+report['ampliado'])
 target=ROOT/'evidencias/rendimiento';target.mkdir(exist_ok=True)
 (target/'resultado.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=True))

if __name__=='__main__':main()
