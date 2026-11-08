"""Crea un esquema auxiliar aislado para identidades, sesiones y revisiones."""
import json,os,re,secrets
from pathlib import Path
from web_api.identity import DDL,SCHEMA
from scripts.respaldos import oracle

def main():
 config=json.loads(os.environ['WEB_AUTH_CONFIG'])
 with oracle(admin=True) as conn,conn.cursor() as cur:
  for name,password,locked in [(SCHEMA,secrets.token_urlsafe(40),True),('TELECOM_AUTH',config['password'],False)]:
   cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:name',name=name)
   if not cur.fetchone()[0]:
    quoted=password.replace('"','""')
    cur.execute(f'CREATE USER {name} IDENTIFIED BY "{quoted}" DEFAULT TABLESPACE USERS QUOTA 50M ON USERS'+(' ACCOUNT LOCK' if locked else ''))
  for ddl in DDL:
   sql=re.sub(r'\bauth_(\w+)',SCHEMA+r'.auth_\1',ddl)
   try:cur.execute(sql)
   except Exception as exc:
    if getattr(exc.args[0],'code',None)!=955:raise
  cur.execute('SELECT column_name FROM all_tab_columns WHERE owner=:owner AND table_name=\'AUTH_USERS\'',owner=SCHEMA)
  if not {'PASSWORD_ALGORITHM','PASSWORD_PARAMS'}.issubset({row[0] for row in cur.fetchall()}):
   raise RuntimeError('Identidades anteriores: ejecuta Migrar-Identidades.ps1 con respaldo privado comprobado.')
  cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.auth_mutex')
  if not cur.fetchone()[0]:cur.execute(f'INSERT INTO {SCHEMA}.auth_mutex(id) VALUES (1)')
  cur.execute('GRANT CREATE SESSION TO TELECOM_AUTH')
  for table,rights in [('users','SELECT,INSERT,UPDATE'),('sessions','SELECT,INSERT,UPDATE,DELETE'),('attempts','SELECT,INSERT,UPDATE,DELETE'),('events','SELECT,INSERT'),('runs','SELECT,INSERT'),('jobs','SELECT,INSERT,UPDATE,DELETE'),('mutex','SELECT,UPDATE')]:
   cur.execute(f'GRANT {rights} ON {SCHEMA}.auth_{table} TO TELECOM_AUTH')
  conn.commit()
 sql='-- Estructura auxiliar; crear cuentas y permisos con scripts/Preparar-Operacion.ps1. Sin claves ni datos de identidad.\n'
 sql+='\n'.join(re.sub(r'\bauth_(\w+)',SCHEMA+r'.auth_\1',ddl)+';' for ddl in DDL)
 (Path(__file__).resolve().parents[1]/'oracle/10_identidades.sql').write_text(sql+'\n',encoding='utf-8')
 print('Esquema auxiliar de identidades y sesiones preparado; datos de negocio sin cambios.')

if __name__=='__main__':main()
