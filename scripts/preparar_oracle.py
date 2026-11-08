"""Crea el esquema vacio del proyecto cuando Oracle termina de arrancar."""
import os
import time
import oracledb

connection = None
for attempt in range(90):
    try:
        connection = oracledb.connect(user='SYS', password=os.environ['BD2_ORACLE_ADMIN_PASSWORD'],
                                     dsn=os.environ['ORACLE_DSN'], mode=oracledb.AUTH_MODE_SYSDBA,
                                     tcp_connect_timeout=5)
        break
    except oracledb.Error:
        if attempt % 10 == 0:
            print('Esperando disponibilidad de Oracle...', flush=True)
        time.sleep(2)
if connection is None:
    raise SystemExit('Oracle aun no acepta conexiones; revisar el estado del contenedor.')
with connection:
    with connection.cursor() as cur:
        cur.execute("select count(*) from dba_tablespaces where tablespace_name = 'TELECOM_DATA'")
        if cur.fetchone()[0] == 0:
            cur.execute("create tablespace TELECOM_DATA datafile '/opt/oracle/oradata/telecom_data01.dbf' size 32M autoextend on next 8M maxsize 256M")
        cur.execute("select count(*) from dba_users where username = 'TELECOM_OWNER'")
        if cur.fetchone()[0] == 0:
            password = os.environ['ORACLE_PASSWORD']
            if not password.isalnum():
                raise SystemExit('La clave generada debe ser alfanumerica.')
            try:
                cur.execute('create user TELECOM_OWNER identified by "' + password + '" default tablespace TELECOM_DATA temporary tablespace TEMP quota 128M on TELECOM_DATA')
            except oracledb.Error as exc:
                raise SystemExit('Error al crear esquema Oracle: ' + str(exc.args[0].code)) from None
        cur.execute('grant CREATE SESSION, CREATE TABLE, CREATE SEQUENCE, CREATE VIEW, CREATE PROCEDURE, CREATE TRIGGER to TELECOM_OWNER')
print('Oracle: esquema TELECOM_OWNER preparado en FREEPDB1.')
