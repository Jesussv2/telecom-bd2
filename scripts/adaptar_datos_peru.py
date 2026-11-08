"""Actualiza exclusivamente muestras intactas v1; copia previa y compensación de MongoDB.

Sin --apply solo presenta el plan. No elimina ni inserta registros de negocio.
Oracle se revierte si falla la migración; MongoDB se compensa mediante comparación.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime,timezone
from pathlib import Path
import oracledb
from bson import json_util
from pymongo import MongoClient
from scripts.modelo_telecom import TABLES,COLLECTIONS,fixture,fixture_v1

ROOT=Path(__file__).resolve().parents[1]

def columns(table):
    return [field.split()[0] for field in TABLES[table] if not field.startswith(('CHECK','CONSTRAINT'))]

def dataset():
    old_rows,old_docs=fixture_v1(); new_rows,new_docs=fixture()
    old={t:[dict(zip(columns(t),row)) for row in old_rows[t]] for t in TABLES}
    new={t:[dict(zip(columns(t),row)) for row in new_rows[t]] for t in TABLES}
    old.update(old_docs); new.update(new_docs)
    return old,new

def build_plan(current,old,new,previous=None):
    actions=[]; status={}
    for name in old:
        pk=columns(name)[0] if name in TABLES else '_id'
        lookup={row[pk]:row for row in current[name]}
        counts={'actualizar':0,'ya_adaptados':0,'editados_conservados':0,'ausentes':0,'ajenos_conservados':0}
        for index,(before,after) in enumerate(zip(old[name],new[name])):
            existing=lookup.get(before[pk])
            if existing is None: counts['ausentes']+=1
            elif existing==after: counts['ya_adaptados']+=1
            elif existing==before or (previous is not None and existing==previous[name][index]):
                counts['actualizar']+=1; actions.append((name,pk,existing,after))
            else: counts['editados_conservados']+=1
        counts['ajenos_conservados']=len(set(lookup)-{row[pk] for row in old[name]})
        status[name]=counts
    return actions,status

def snapshot(conn,db):
    current={}
    with conn.cursor() as cur:
        for name in TABLES:
            cols=columns(name); cur.execute(f'SELECT {",".join(cols)} FROM {name} ORDER BY {cols[0]}')
            current[name]=[dict(zip(cols,row)) for row in cur.fetchall()]
    for name in COLLECTIONS: current[name]=list(db[name].find({}).sort('_id',1))
    return current

def backup(current,actions):
    destination=ROOT/'exportaciones'/('antes_peru_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    destination.mkdir(parents=True,exist_ok=False)
    contents=json_util.dumps({'fecha_utc':datetime.now(timezone.utc),'datos':current,
        'registros_a_actualizar':[{'modulo':name,'clave':before[pk]} for name,pk,before,after in actions]},ensure_ascii=False,indent=2)
    file=destination/'datos.extjson'
    with file.open('x',encoding='utf-8') as stream: stream.write(contents)
    (destination/'SHA256.txt').write_text(hashlib.sha256(file.read_bytes()).hexdigest()+'  datos.extjson\n',encoding='ascii')
    return file

def migrate(conn,db,actions):
    completed=[]
    try:
        with conn.cursor() as cur:
            # Bloquea y verifica de nuevo para no pisar ediciones concurrentes.
            for name,pk,before,after in actions:
                if name not in TABLES: continue
                cols=columns(name)
                cur.execute(f'SELECT {",".join(cols)} FROM {name} WHERE {pk}=:key FOR UPDATE NOWAIT',key=before[pk])
                row=cur.fetchone()
                if row is None or dict(zip(cols,row))!=before: raise RuntimeError('Cambió un registro Oracle durante la adaptación: '+name)
                values={k:v for k,v in after.items() if k!=pk}
                sql=f'UPDATE {name} SET '+','.join(k+'=:'+k for k in values)+f' WHERE {pk}=:row_key'
                cur.execute(sql,dict(values,row_key=before[pk]))
            for name,pk,before,after in actions:
                if name not in COLLECTIONS: continue
                result=db[name].replace_one(before,after)
                if result.matched_count!=1: raise RuntimeError('Cambió un documento durante la adaptación: '+name)
                completed.append((name,before,after))
        conn.commit()
    except Exception:
        conn.rollback()
        conflicts=[]
        for name,before,after in reversed(completed):
            if db[name].replace_one(after,before).matched_count!=1: conflicts.append(name)
        if conflicts: raise RuntimeError('Compensación incompleta; revisar copia previa. Módulos: '+','.join(conflicts))
        raise

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--apply',action='store_true'); args=parser.parse_args()
    old,new=dataset()
    # Reconoce también la primera adaptación de esta sesión, anterior al ajuste horario.
    from scripts.datos_peru import contextualize
    previous_rows,previous_docs=contextualize(*fixture_v1(),local_hours=False)
    previous={t:[dict(zip(columns(t),row)) for row in previous_rows[t]] for t in TABLES}
    previous.update(previous_docs)
    with oracledb.connect(user=os.environ['ORACLE_USER'],password=os.environ['ORACLE_PASSWORD'],dsn=os.environ['ORACLE_DSN']) as conn, MongoClient(
        os.environ['MONGO_HOST'],int(os.environ['MONGO_PORT']),username=os.environ['MONGO_USER'],password=os.environ['MONGO_PASSWORD'],
        authSource=os.environ['MONGO_AUTH_SOURCE'],tz_aware=True,serverSelectionTimeoutMS=5000) as mongo:
        db=mongo[os.environ['MONGO_DB']]
        current=snapshot(conn,db); actions,status=build_plan(current,old,new,previous)
        report={'fecha_utc':datetime.now(timezone.utc).isoformat(),'aplicado':False,'plan':status}
        print(json.dumps(status,ensure_ascii=False,indent=2))
        if args.apply:
            if actions:
                copied=backup(current,actions); report['copia_previa']=str(copied)
                print('Copia previa verificada: '+str(copied),flush=True)
                migrate(conn,db,actions)
            final=snapshot(conn,db)
            expected={name:[row.copy() for row in rows] for name,rows in current.items()}
            for name,pk,before,after in actions:
                expected[name]=[after if row[pk]==before[pk] else row for row in expected[name]]
            if final!=expected: raise RuntimeError('La verificación posterior no coincide. Revisar copia previa; no se reescriben cambios ajenos.')
            report.update(aplicado=True,actualizados=len(actions),registros={name:len(records) for name,records in final.items()})
            (ROOT/'evidencias'/'adaptacion_peru.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            print('Adaptación completa: '+str(len(actions))+' muestras actualizadas; relaciones e identificadores conservados.')

if __name__=='__main__': main()
