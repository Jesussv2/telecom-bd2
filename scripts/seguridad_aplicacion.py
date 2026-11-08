"""Cuentas Oracle con permisos de aplicación; no modifica las cuentas de diseño."""
import os
import oracledb
from modelo_telecom import TABLES

with oracledb.connect(user='SYS',password=os.environ['BD2_ORACLE_ADMIN_PASSWORD'],dsn=os.environ['ORACLE_DSN'],mode=oracledb.AUTH_MODE_SYSDBA) as conn:
    with conn.cursor() as cur:
        for username,variable in [('TELECOM_APP','BD2_ORACLE_APP_PASSWORD'),('TELECOM_LECTOR','BD2_ORACLE_READER_PASSWORD')]:
            cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:u',u=username)
            if not cur.fetchone()[0]:
                password=os.environ[variable]
                if not password.isalnum(): raise ValueError('Formato de clave generado incorrecto.')
                cur.execute(f'CREATE USER {username} IDENTIFIED BY "{password}"')
            cur.execute(f'GRANT CREATE SESSION TO {username}')
            permissions='SELECT, INSERT, UPDATE, DELETE' if username=='TELECOM_APP' else 'SELECT'
            for table in TABLES:
                cur.execute(f'GRANT {permissions} ON TELECOM_OWNER.{table} TO {username}')
print('Oracle: operador y lector preparados con permisos sobre las nueve tablas.')
