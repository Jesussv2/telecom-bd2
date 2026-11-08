"""Crea dos tablas auxiliares, carga INEI y clasifica solo estaciones de muestra intactas."""
import json,os,unicodedata
from datetime import datetime,timezone
from pathlib import Path
import oracledb
from web_api.geography import catalog
from scripts.datos_peru import LOCATIONS
from scripts.modelo_telecom import fixture

ROOT=Path(__file__).resolve().parents[1]
DDL={
 'UBIGEO_PERU':"CREATE TABLE UBIGEO_PERU (ubigeo VARCHAR2(6) PRIMARY KEY CHECK(REGEXP_LIKE(ubigeo,'^[0-9]{6}$')),departamento VARCHAR2(100) NOT NULL,provincia VARCHAR2(100) NOT NULL,distrito VARCHAR2(100) NOT NULL)",
 'ESTACION_UBIGEO':'CREATE TABLE ESTACION_UBIGEO (id_estacion NUMBER(10) PRIMARY KEY REFERENCES ESTACION_BASE(id_estacion) ON DELETE CASCADE,ubigeo VARCHAR2(6) NOT NULL REFERENCES UBIGEO_PERU(ubigeo))',
}
def normalized(value):return ''.join(c for c in unicodedata.normalize('NFD',value.casefold()) if unicodedata.category(c)!='Mn').replace('prov. const. del callao','callao')
data=catalog(); lookup={(normalized(r['departamento']),normalized(r['provincia']),normalized(r['distrito'])):r['ubigeo'] for r in data}
seed,_=fixture()
with oracledb.connect(user=os.environ['ORACLE_USER'],password=os.environ['ORACLE_PASSWORD'],dsn=os.environ['ORACLE_DSN']) as conn,conn.cursor() as cur:
    cur.execute('SELECT table_name FROM user_tables'); existing={r[0] for r in cur}
    for name,ddl in DDL.items():
        if name not in existing: cur.execute(ddl)
    cur.execute('SELECT index_name FROM user_indexes'); indices={r[0] for r in cur}
    if 'IX_ESTACION_UBIGEO' not in indices: cur.execute('CREATE INDEX ix_estacion_ubigeo ON ESTACION_UBIGEO(ubigeo)')
    cur.execute('SELECT ubigeo,departamento,provincia,distrito FROM UBIGEO_PERU'); old={r[0]:r[1:] for r in cur}
    for row in data:
        values=(row['departamento'],row['provincia'],row['distrito'])
        if row['ubigeo'] in old and old[row['ubigeo']]!=values: raise RuntimeError('El catálogo existente difiere. Requiere revisión: '+row['ubigeo'])
    cur.executemany('INSERT INTO UBIGEO_PERU(ubigeo,departamento,provincia,distrito) VALUES (:ubigeo,:departamento,:provincia,:distrito)',[row for row in data if row['ubigeo'] not in old])
    cur.execute('SELECT id_estacion FROM ESTACION_UBIGEO'); classified={r[0] for r in cur}
    cur.execute('SELECT id_estacion,codigo,nombre,distrito,direccion FROM ESTACION_BASE'); stations=cur.fetchall(); added=0
    for key,code,name,district,address in stations:
        if key in classified or not 1<=key<=30: continue
        sample=seed['ESTACION_BASE'][key-1]
        if (code,name,district,address)!=(sample[1],sample[2],sample[3],sample[4]): continue
        district_,province,department,*_=LOCATIONS[key-1]
        ubigeo=lookup[(normalized(department),normalized(province),normalized(district_))]
        cur.execute('INSERT INTO ESTACION_UBIGEO(id_estacion,ubigeo) VALUES (:id,:code)',id=key,code=ubigeo); added+=1
    conn.commit()
    for table in DDL:
        if table=='UBIGEO_PERU':
            cur.execute("SELECT privilege FROM user_tab_privs_made WHERE table_name='UBIGEO_PERU' AND grantee='TELECOM_APP'")
            for privilege, in cur.fetchall():
                if privilege in {'INSERT','UPDATE','DELETE'}: cur.execute(f'REVOKE {privilege} ON UBIGEO_PERU FROM TELECOM_APP')
        permissions='SELECT' if table=='UBIGEO_PERU' else 'SELECT,INSERT,UPDATE,DELETE'
        cur.execute(f'GRANT {permissions} ON {table} TO TELECOM_APP')
        cur.execute(f'GRANT SELECT ON {table} TO TELECOM_LECTOR')
    cur.execute('SELECT COUNT(*) FROM ESTACION_UBIGEO'); total=cur.fetchone()[0]
report={'fecha_utc':datetime.now(timezone.utc).isoformat(),'catalogo':len(data),'estaciones_clasificadas':total,'nuevas_clasificaciones':added,'tablas_originales_modificadas':False}
(ROOT/'evidencias/ubicaciones.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'oracle/07_ubicaciones.sql').write_text('-- Tablas auxiliares. Ejecutar como TELECOM_OWNER solo si no existen.\n'+';\n'.join(DDL.values())+';\nCREATE INDEX ix_estacion_ubigeo ON ESTACION_UBIGEO(ubigeo);\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
