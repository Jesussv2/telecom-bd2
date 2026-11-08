"""Amplía una vez las 30 muestras de cada módulo, sin reemplazar originales."""
import copy,json,os,secrets,uuid
from datetime import datetime,timezone
from pathlib import Path
from bson import ObjectId
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from app.metadata import fields
from scripts.modelo_telecom import TABLES,COLLECTIONS
from scripts.respaldos import oracle,digest_rows
from web_api.server import WebService
from web_api import changes,integrity
from web_api.identity import Store
from web_api.validation import validate_form

ROOT=Path(__file__).resolve().parents[1]
ACTOR='sistema:duplicacion'

def main():
 svc=WebService(json.loads(os.environ['WEB_DB_CONFIG'])['operator']);state=Store(json.loads(os.environ['WEB_AUTH_CONFIG']))
 operation=str(uuid.uuid4());tag=operation.replace('-','')[:6];mapping={name:{} for name in TABLES}
 journal={'operacion':operation,'actor':ACTOR,'fecha_utc':datetime.now(timezone.utc).isoformat(),'estado':'PREPARACION','mapas_oracle':mapping}
 folder=ROOT/'evidencias/duplicacion';folder.mkdir(exist_ok=True);file=folder/(operation+'.json')
 def checkpoint(status):
  journal['estado']=status;file.write_text(json.dumps(journal,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
 originals={};clones={};committed=False
 try:
  before=svc.overview();journal['antes']=before
  if any(v!=30 for v in before.values()):raise RuntimeError('Se esperaba una carga de 30 por módulo; no se duplicó para evitar repetir la ampliación.')
  check=integrity.run(svc,state,ACTOR)
  if check['status']!='CLEAN':raise RuntimeError('Primero deben resolverse las referencias existentes.')
  docs={name:list(svc.db[name].find({})) for name in COLLECTIONS}
  with oracle() as conn,conn.cursor() as cur:
   # Orden fijo y rechazo inmediato si otro escritor usa las tablas.
   for name in TABLES:cur.execute(f'LOCK TABLE TELECOM_OWNER.{name} IN SHARE ROW EXCLUSIVE MODE NOWAIT')
   for name in TABLES:
    cols=list(fields(name));cur.execute(f'SELECT {",".join(cols)} FROM TELECOM_OWNER.{name} ORDER BY {cols[0]}')
    originals[name]=[dict(zip(cols,row)) for row in cur.fetchall()]
    if len(originals[name])!=30:raise RuntimeError('Los datos cambiaron antes de obtener el bloqueo.')
   cur.execute('SELECT id_estacion,ubigeo FROM TELECOM_OWNER.ESTACION_UBIGEO');locations=dict(cur.fetchall())
   journal['huellas_originales']={name:digest_rows(rows) for name,rows in {**originals,**docs}.items()}
   checkpoint('ORIGINALES_LEIDOS')
   used_docs={(r['tipo_documento'],r['numero_documento']) for r in originals['CLIENTE']}
   used_phones={r['numero'] for r in originals['LINEA']};used_iccid={r['iccid'] for r in originals['LINEA']}
   def numeric(prefix,size,used):
    while True:
     candidate=prefix+''.join(str(secrets.randbelow(10)) for _ in range(size-len(prefix)))
     if candidate not in used:used.add(candidate);return candidate
   for name,records in originals.items():
    primary=next(iter(fields(name)));clones[name]=[]
    for index,row in enumerate(records):
     values={k:v for k,v in row.items() if k!=primary}
     for key,spec in fields(name).items():
      if spec.get('ref'):
       target=spec['ref'][0];values[key]=mapping[target][int(values[key])]
     for key in ['codigo','numero_serie','numero_operacion']:
      if key in values:values[key]=f'D2-{tag}-{index+1:04d}'
     if 'nombre' in values:
      limit=fields(name)['nombre']['maxLength'];values['nombre']=values['nombre'][:limit-8]+' [COPIA]'
     if name=='CLIENTE':
      kind=values['tipo_documento'];size={'DNI':8,'CE':9,'RUC':11}[kind]
      taken={v for k,v in used_docs if k==kind};number=numeric('20' if kind=='RUC' else '8',size,taken)
      used_docs.add((kind,number));values['numero_documento']=number
      if values.get('correo'):values['correo']=f'copia.{tag}.{index+1}@example.test'
     if name=='LINEA':values['numero']=numeric('9',9,used_phones);values['iccid']=numeric('89510',20,used_iccid)
     validate_form(name,values)
     key=svc._insert(cur,name,values);mapping[name][row[primary]]=key
     if name=='ESTACION_BASE' and row[primary] in locations:
      cur.execute('INSERT INTO TELECOM_OWNER.ESTACION_UBIGEO(id_estacion,ubigeo) VALUES (:id,:code)',id=key,code=locations[row[primary]])
     after=changes.oracle_record(cur,name,str(key));clones[name].append(after)
     changes.oracle_audit(cur,changes.event(name,key,'CREAR',None,after,ACTOR,operation))
   checkpoint('ANTES_COMMIT_ORACLE');conn.commit();committed=True;checkpoint('ORACLE_CONFIRMADO')
  copies={}
  for name,records in docs.items():
   copies[name]=[]
   for row in records:
    doc=copy.deepcopy(row);doc['_id']=ObjectId()
    for path,table,value in integrity.refs(name,row):
     node=doc;parts=path.split('.')
     for part in parts[:-1]:node=node[int(part)] if isinstance(node,list) else node[part]
     target=mapping[table][value]
     if isinstance(node,list):node[int(parts[-1])]=target
     else:node[parts[-1]]=target
    copies[name].append(doc)
  journal['nuevos_objectid']={name:[str(d['_id']) for d in records] for name,records in copies.items()};checkpoint('ANTES_COMMIT_MONGO')
  def transaction(session):
   for name,records in copies.items():
    svc.db[name].insert_many(records,session=session)
    events=[]
    for row in records:
     item=changes.event(name,row['_id'],'CREAR',None,row,ACTOR,operation);events.append(dict(item,_id=item['id']))
    svc.db.auditoria_web.insert_many(events,session=session)
  with svc.mongo.start_session() as session:
   session.with_transaction(transaction,read_concern=ReadConcern('snapshot'),write_concern=WriteConcern('majority'),max_commit_time_ms=10000)
  checkpoint('AMBOS_CONFIRMADOS')
  after=svc.overview();journal['despues']=after
  if any(after[name]!=2*before[name] for name in before):raise RuntimeError('Los conteos finales no coinciden con el doble.')
  with oracle() as conn,conn.cursor() as cur:
   for name,records in originals.items():
    primary=next(iter(fields(name)));cols=list(fields(name));cur.execute(f'SELECT {",".join(cols)} FROM TELECOM_OWNER.{name}')
    old_ids={r[primary] for r in records};current=[dict(zip(cols,r)) for r in cur.fetchall() if r[0] in old_ids]
    if digest_rows(current)!=digest_rows(records):raise RuntimeError('Cambió un registro original: '+name)
  for name,records in docs.items():
   current=list(svc.db[name].find({'_id':{'$in':[r['_id'] for r in records]}}))
   if digest_rows(current)!=digest_rows(records):raise RuntimeError('Cambió un documento original: '+name)
  check=integrity.run(svc,state,ACTOR);journal['consistencia']=check
  if check['status']!='CLEAN':raise RuntimeError('La comprobación final encontró problemas.')
  journal['originales_sin_cambios']=True;journal['auditorias_nuevas']=sum(before.values());checkpoint('VERIFICADO')
  (folder/'ultima_duplicacion.txt').write_text(str(file),encoding='utf-8')
  print(json.dumps({'estado':'VERIFICADO','total_antes':sum(before.values()),'total_despues':sum(after.values()),'por_modulo':after,'evidencia':str(file)}))
 except Exception:
  # Nunca se sobrescribe el origen ni se elimina una copia cuyo commit sea incierto.
  # El diario identifica exactamente los registros creados para recuperar/revisar.
  checkpoint('REQUIERE_REVISION' if committed else 'REVERTIDO_ORACLE')
  raise
 finally:svc.close();state.close()

if __name__=='__main__':main()
