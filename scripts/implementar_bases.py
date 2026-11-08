"""Genera entregables y, con --apply, crea/carga el modelo sin borrar datos."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import oracledb
from bson import json_util
from pymongo import MongoClient
from pymongo.errors import WriteError
from modelo_telecom import TABLES, INDEXES, COLLECTIONS, fixture

ROOT=Path(__file__).resolve().parents[1]
ROWS,DOCS=fixture()
def columns(table):
    return [field.split()[0] for field in TABLES[table] if not field.startswith(('CHECK','CONSTRAINT'))]
def ddl(table):
    return 'CREATE TABLE '+table+' (\n  '+',\n  '.join(TABLES[table])+'\n)'
def literal(value):
    if value is None: return 'NULL'
    if isinstance(value,datetime): return "TIMESTAMP '"+value.strftime('%Y-%m-%d %H:%M:%S')+"'"
    if isinstance(value,str): return "'"+value.replace("'","''")+"'"
    return str(value)
def generate():
    for name in ['oracle','mongodb','diagramas','evidencias']:
        (ROOT/name).mkdir(exist_ok=True)
    statements=[ddl(t)+';' for t in TABLES]
    statements += [f'CREATE INDEX {name} ON {table} ({fields});' for name,(table,fields) in INDEXES.items()]
    (ROOT/'oracle/01_esquema.sql').write_text('-- Ejecutar como TELECOM_OWNER en un esquema vacio. No elimina objetos.\nWHENEVER SQLERROR EXIT SQL.SQLCODE\n'+'\n\n'.join(statements)+'\n',encoding='utf-8')
    inserts=[]
    for t,rows in ROWS.items():
        for row in rows:
            inserts.append(f"INSERT INTO {t} ({','.join(columns(t))}) VALUES ({','.join(map(literal,row))});")
    (ROOT/'oracle/03_datos.sql').write_text('-- Datos sinteticos Peru v2; documentos y numeros ficticios, no verificados ni utilizables.\n-- Ejecutar una sola vez sobre tablas vacias. Importes en PEN; timestamps UTC.\nWHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK\n'+'\n'.join(inserts)+'\nCOMMIT;\n',encoding='utf-8')
    (ROOT/'oracle/05_verificacion.sql').write_text('\n'.join(f"SELECT '{t}' AS TABLA, COUNT(*) AS REGISTROS FROM {t};" for t in TABLES)+'\n',encoding='utf-8')
    (ROOT/'mongodb/modelo.json').write_text(json.dumps(COLLECTIONS,ensure_ascii=False,indent=2),encoding='utf-8')
    create=['// Ejecutar como administrador. No elimina colecciones existentes.','const base = db.getSiblingDB("telecom_operaciones");']
    indexes=['const base = db.getSiblingDB("telecom_operaciones");']
    seed=['// Datos sinteticos Peru v2. No representan abonados, ubicaciones de antenas ni cobertura reales.', '// Ejecutar una sola vez sobre colecciones vacias.','const base = db.getSiblingDB("telecom_operaciones");']
    for name,spec in COLLECTIONS.items():
        create.append('base.createCollection('+json.dumps(name)+','+json.dumps({'validator':spec['validator'],'validationLevel':'strict','validationAction':'error'},ensure_ascii=False)+');')
        for idx in spec['indexes']:
            indexes.append('base.getCollection('+json.dumps(name)+').createIndex('+json.dumps(dict(idx))+');')
        data=json_util.dumps(DOCS[name],ensure_ascii=False)
        seed.append('base.getCollection('+json.dumps(name)+').insertMany(EJSON.parse('+json.dumps(data,ensure_ascii=False)+'));')
    for filename,lines in [('01_colecciones.js',create),('02_indices.js',indexes),('04_datos.js',seed)]:
        (ROOT/'mongodb'/filename).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    er=['erDiagram','  CLIENTE ||--o{ CONTRATO : contrata','  PLAN_SERVICIO ||--o{ CONTRATO : define','  CONTRATO ||--o| LINEA : asigna','  CONTRATO ||--o{ PAGO : recibe','  LINEA ||--o{ SOLICITUD_ATENCION : genera','  ESTACION_BASE ||--o{ ANTENA : contiene','  ESTACION_BASE ||--o{ EQUIPO : aloja']
    for t in TABLES:
        er.append('  '+t+' {')
        for definition in TABLES[t]:
            if definition.startswith(('CHECK','CONSTRAINT')): continue
            name,kind,*rest=definition.split()
            er.append('    '+kind.split('(')[0]+' '+name+(' PK' if 'PRIMARY KEY' in definition else ' FK' if 'REFERENCES' in definition else ''))
        er.append('  }')
    (ROOT/'diagramas/ER_telecom.mmd').write_text('\n'.join(er)+'\n',encoding='utf-8')
    graph=['flowchart LR','  subgraph Oracle','    L[LINEA]','    A[ANTENA]','    E[EQUIPO]','    S[SOLICITUD_ATENCION]','    B[ESTACION_BASE]','  end','  subgraph MongoDB']
    graph += [f'    {name}["{name}"]' for name in COLLECTIONS]
    graph += ['  end','  L -. id_linea .-> consumos_servicio','  L -. id_linea .-> registros_conexion','  A -. id_antena .-> mediciones_senal','  A -. id_antena .-> registros_conexion','  A -. id_antena .-> eventos_red','  B -. id_estacion .-> eventos_red','  E -. id_equipo .-> eventos_red','  E -. id_equipo .-> logs_tecnicos','  S -. id_solicitud .-> reportes_incidencia','  A -. recursos .-> reportes_incidencia','  E -. recursos .-> reportes_incidencia']
    (ROOT/'diagramas/referencias_documentales.mmd').write_text('\n'.join(graph)+'\n',encoding='utf-8')
    print('Scripts SQL, mongosh, datos y diagramas editables generados.',flush=True)

def verify(conn,db):
    result={'fecha_utc':datetime.now(timezone.utc).isoformat(),'oracle':{},'mongodb':{},'referencias_huerfanas':0,'pruebas_negativas':[]}
    with conn.cursor() as cur:
        for t in TABLES:
            cur.execute(f'SELECT COUNT(*) FROM {t}')
            count=cur.fetchone()[0]
            assert count>=30, (t,count)
            result['oracle'][t]=count
        ids={}
        for table in TABLES:
            cur.execute(f'SELECT {columns(table)[0]} FROM {table}')
            ids[table]={r[0] for r in cur}
        cur.execute('SELECT id_antena,id_estacion FROM ANTENA'); antennas=dict(cur.fetchall())
        cur.execute('SELECT id_equipo,id_estacion FROM EQUIPO'); equipment=dict(cur.fetchall())
        for name,spec in COLLECTIONS.items():
            count=db[name].count_documents({})
            assert count>=30,(name,count)
            info=db[name].index_information()
            for index in spec['indexes']:
                assert any(list(v['key'])==index for v in info.values()),(name,index)
            result['mongodb'][name]=count
            for document in db[name].find({}):
                for field,target in [('id_linea','LINEA'),('id_antena','ANTENA'),('id_equipo','EQUIPO'),('id_estacion','ESTACION_BASE'),('id_solicitud','SOLICITUD_ATENCION')]:
                    if field in document:
                        assert document[field] in ids[target],(name,field,document[field])
                if name=='eventos_red':
                    for field,lookup in [('id_antena',antennas),('id_equipo',equipment)]:
                        if field in document: assert lookup[document[field]]==document['id_estacion']
                for field,target in [('id_antena','ANTENA'),('id_equipo','EQUIPO')]:
                    for value in document.get('recursos',{}).get(field,[]): assert value in ids[target]
        # Actualizaciones deliberadamente invalidas, siempre revertidas.
        for label,sql,code in [
            ('oracle_monto_negativo','UPDATE PAGO SET monto=-1 WHERE id_pago=1',2290),
            ('oracle_fk_inexistente','UPDATE CONTRATO SET id_cliente=999999 WHERE id_contrato=1',2291),
            ('oracle_numero_duplicado','UPDATE LINEA SET numero=(SELECT numero FROM LINEA WHERE id_linea=1) WHERE id_linea=2',1),
            ('oracle_nombre_obligatorio','UPDATE CLIENTE SET nombre=NULL WHERE id_cliente=1',1407),
            ('oracle_cierre_incoherente',"UPDATE SOLICITUD_ATENCION SET estado='CERRADA',fecha_cierre=NULL WHERE id_solicitud=1",2290),
        ]:
            try: cur.execute(sql)
            except oracledb.Error as exc:
                assert exc.args[0].code==code,(label,exc.args[0].code)
                result['pruebas_negativas'].append(label)
            else: raise AssertionError('Restriccion no aplicada: '+label)
            finally: conn.rollback()
    for name,change in [('consumos_servicio',{'fecha':'ayer'}),('consumos_servicio',{'cantidad':-1}),('consumos_servicio',{'servicio':'VOZ','unidad':'MB'}),('eventos_red',{'tipo':'FALLO_ANTENA','id_antena':None}),('mediciones_senal',{'metricas':{'rsrp_dbm':-80}}),('registros_conexion',{'fin':datetime(2000,1,1,tzinfo=timezone.utc)})]:
        document=db[name].find_one({}); document.pop('_id'); document.update(change)
        try: inserted=db[name].insert_one(document)
        except WriteError as exc:
            assert exc.code==121
            result['pruebas_negativas'].append('mongo_'+name+'_'+next(iter(change)))
        else:
            db[name].delete_one({'_id':inserted.inserted_id})
            raise AssertionError('Validador no aplicado: '+name)
    return result

def apply(verify_only=False):
    with oracledb.connect(user=os.environ['ORACLE_USER'],password=os.environ['ORACLE_PASSWORD'],dsn=os.environ['ORACLE_DSN']) as conn, MongoClient('127.0.0.1',27018,username='bd2_admin',password=os.environ['BD2_MONGO_ADMIN_PASSWORD'],authSource='admin',serverSelectionTimeoutMS=5000) as client:
        db=client['telecom_operaciones']
        if not verify_only:
            with conn.cursor() as cur:
                cur.execute('SELECT table_name FROM user_tables'); present={r[0] for r in cur}
                for table in TABLES:
                    if table not in present: cur.execute(ddl(table))
                cur.execute('SELECT index_name FROM user_indexes'); indexes={r[0] for r in cur}
                for name,(table,fields) in INDEXES.items():
                    if name.upper() not in indexes: cur.execute(f'CREATE INDEX {name} ON {table} ({fields})')
                counts=[]
                for table in TABLES:
                    cur.execute(f'SELECT COUNT(*) FROM {table}'); counts.append(cur.fetchone()[0])
                if not any(counts):
                    for table,rows in ROWS.items():
                        binds=','.join(':'+str(i+1) for i in range(len(columns(table))))
                        cur.executemany(f'INSERT INTO {table} ({",".join(columns(table))}) VALUES ({binds})',rows)
                    conn.commit()
                elif not all(n>=30 for n in counts):
                    raise RuntimeError('Carga Oracle parcial detectada; revisar sin borrar datos.')
            for name,spec in COLLECTIONS.items():
                if name not in db.list_collection_names():
                    db.create_collection(name,validator=spec['validator'],validationLevel='strict',validationAction='error')
                else:
                    current=db.command('listCollections',filter={'name':name})['cursor']['firstBatch'][0]['options']
                    if current.get('validator')!=spec['validator']:
                        raise RuntimeError('El validador existente difiere: '+name)
                for index in spec['indexes']: db[name].create_index(index)
                for doc in DOCS[name]:
                    if db[name].find_one({'_id':doc['_id']}) is None: db[name].insert_one(doc)
            print('Estructura y datos preparados; verificando integridad y restricciones...',flush=True)
        result=verify(conn,db)
        (ROOT/'evidencias/verificacion_modelo.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--apply',action='store_true'); parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args(); generate()
    if args.apply or args.verify_only: apply(args.verify_only)
