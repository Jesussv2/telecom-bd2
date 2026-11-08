"""Data Pump privado, cifrado y recuperación comprobada en destinos nuevos."""
import argparse
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import uuid
from datetime import datetime,timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from scripts import respaldos as native
from scripts.fingerprints import source_snapshot
from scripts.private_crypto import protect_folder,save_key,encrypt,decrypt_files

ROOT=Path(__file__).resolve().parents[1]
SOURCE='TELECOM_AUTH_OWNER'
DIRECTORY='DATA_PUMP_DIR'
TABLES=['AUTH_MUTEX','AUTH_USERS','AUTH_SESSIONS','AUTH_ATTEMPTS','AUTH_EVENTS','AUTH_RUNS','AUTH_JOBS']


def package_path(value):
    path=Path(value).resolve();base=(ROOT/'exportaciones/identidades_privadas').resolve()
    if not path.is_relative_to(base) or path==base:raise ValueError('Destino privado no permitido.')
    return path


def check_directory(admin):
    with admin.cursor() as cur:
        cur.execute('SELECT directory_name FROM dba_directories WHERE directory_name=:name',name=DIRECTORY)
        if not cur.fetchone():raise RuntimeError('No existe el directorio privado de Data Pump.')
        cur.execute("SELECT username FROM dba_users WHERE username LIKE 'TELECOM%' OR username LIKE 'BD2_%'")
        project={row[0] for row in cur}|{'PUBLIC'}
        cur.execute('SELECT grantee,granted_role FROM dba_role_privs');roles=cur.fetchall()
        while True:
            expanded=project|{role for grantee,role in roles if grantee in project}
            if expanded==project:break
            project=expanded
        cur.execute('SELECT grantee FROM dba_tab_privs WHERE table_name=:name AND privilege IN (\'READ\',\'WRITE\')',name=DIRECTORY)
        if any(row[0] in project for row in cur):raise RuntimeError('El directorio privado concede acceso a una cuenta del proyecto.')


def filename(value):
    if not re.fullmatch(r'auth_[a-z]+_[a-f0-9]{12}\.(dmp|log)',value):raise ValueError('Nombre privado no permitido.')
    return value


def server_read(admin,name):
    filename(name)
    with admin.cursor() as cur:
        cur.execute('SELECT BFILENAME(:directory,:name) FROM dual',directory=DIRECTORY,name=name)
        lob=cur.fetchone()[0];lob.open()
        try:
            if lob.size()>128*1024*1024:raise RuntimeError('El respaldo privado supera el límite de memoria de esta herramienta.')
            output=io.BytesIO();offset=1
            while offset<=lob.size():
                block=lob.read(offset,1024*1024);output.write(block);offset+=len(block)
            return output.getvalue()
        finally:lob.close()


def server_write(admin,name,data):
    filename(name)
    with admin.cursor() as cur:
        cur.execute('SELECT DBMS_LOB.FILEEXISTS(BFILENAME(:directory,:name)) FROM dual',directory=DIRECTORY,name=name)
        if cur.fetchone()[0]:raise RuntimeError('El archivo privado de destino ya existe.')
    blob=admin.createlob(__import__('oracledb').DB_TYPE_BLOB)
    try:
        blob.write(data)
        with admin.cursor() as cur:
            cur.execute("""DECLARE f UTL_FILE.FILE_TYPE; contents BLOB:=:data; pos PLS_INTEGER:=1; n PLS_INTEGER;
BEGIN f:=UTL_FILE.FOPEN(:directory,:name,'wb',32767);
WHILE pos<=DBMS_LOB.GETLENGTH(contents) LOOP n:=LEAST(32767,DBMS_LOB.GETLENGTH(contents)-pos+1); UTL_FILE.PUT_RAW(f,DBMS_LOB.SUBSTR(contents,n,pos),TRUE); pos:=pos+n; END LOOP;
UTL_FILE.FCLOSE(f);
EXCEPTION WHEN OTHERS THEN IF UTL_FILE.IS_OPEN(f) THEN UTL_FILE.FCLOSE(f); END IF; RAISE; END;""",data=blob,directory=DIRECTORY,name=name)
    finally:del blob


def server_remove(admin,names):
    with admin.cursor() as cur:
        for name in names:
            filename(name)
            cur.execute('SELECT DBMS_LOB.FILEEXISTS(BFILENAME(:directory,:name)) FROM dual',directory=DIRECTORY,name=name)
            if cur.fetchone()[0]:cur.callproc('UTL_FILE.FREMOVE',[DIRECTORY,name])


def create_package():
    tag=uuid.uuid4().hex[:12]
    path=package_path(ROOT/'exportaciones/identidades_privadas'/('auth_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+tag))
    path.mkdir(parents=True,exist_ok=False);protect_folder(path)
    key=AESGCM.generate_key(bit_length=256);save_key(path/'clave.dpapi.xml',key)
    dump='auth_exp_'+tag+'.dmp';log='auth_exp_'+tag+'.log'
    with native.oracle(admin=True) as admin,native.mongo() as mongo:
        check_directory(admin);before=source_snapshot(admin,mongo)
        try:
            with admin.cursor() as cur:
                for table in TABLES:cur.execute(f'LOCK TABLE {SOURCE}.{table} IN SHARE MODE NOWAIT')
                cur.execute('SELECT current_scn FROM v$database');scn=cur.fetchone()[0]
            rows=native.oracle_snapshot(admin,SOURCE,TABLES)
            structure=native.oracle_metadata(admin,SOURCE,TABLES)
            with native.oracle(admin=True) as exporter:
                print('Exportando identidades en directorio privado…',flush=True)
                native.datapump(exporter,'EXPORT',dump,log,tag,scn=scn,source=SOURCE,directory=DIRECTORY)
            data=server_read(admin,dump);log_data=server_read(admin,log)
            if re.search(rb'ORA-[0-9]{5}',log_data):raise RuntimeError('Data Pump informó un error al exportar identidades.')
            metadata=json.dumps({'rows':rows,'structure':structure},ensure_ascii=False).encode('utf-8')
            files={name:encrypt(path,name,value,key,tag) for name,value in [('identidades.dmp.aes',data),('metadatos.json.aes',metadata),('exportacion.log.aes',log_data)]}
        finally:
            admin.rollback();server_remove(admin,[dump,log])
        if source_snapshot(admin,mongo)!=before:raise RuntimeError('El origen cambió durante el respaldo privado.')
    manifest={'format':1,'tag':tag,'created_utc':datetime.now(timezone.utc).isoformat(),'source':SOURCE,'directory':DIRECTORY,
              'status':'EXPORTADO','files':files,'tables':{name:row['filas'] for name,row in rows.items()},
              'identity_code_sha256':hashlib.sha256((ROOT/'web_api/identity.py').read_bytes()).hexdigest(),
              'key_protection':'Windows DPAPI usuario/equipo','password_verifiers_publicados':False}
    native.write_json(path/'manifiesto.json',manifest)
    verify_package(path)
    (ROOT/'exportaciones/identidades_privadas/ultimo.txt').write_text(str(path),encoding='utf-8')
    return path


def verify_package(value):
    path=package_path(value);manifest=json.loads((path/'manifiesto.json').read_text(encoding='utf-8'))
    if manifest.get('source')!=SOURCE or not re.fullmatch('[a-f0-9]{12}',manifest.get('tag','')):raise ValueError('Manifiesto privado inválido.')
    decrypted=decrypt_files(path,manifest);metadata=json.loads(decrypted['metadatos.json.aes'])
    if set(metadata['rows'])!=set(TABLES):raise ValueError('El respaldo privado no incluye las siete tablas esperadas.')
    tag=uuid.uuid4().hex[:12];owner=native.ident('BD2_AR_'+tag.upper()+'_B');login=native.ident('BD2_AR_'+tag.upper()+'_A')
    password='R'+secrets.token_hex(24);created=[];dump='auth_restore_'+tag+'.dmp';log='auth_imp_'+tag+'.log'
    report={'status':'EN_PROCESO','oracle_destino':owner,'origen_sobrescrito':False}
    attempt=path/'verificaciones'/tag;attempt.mkdir(parents=True,exist_ok=False)
    with native.oracle(admin=True) as admin,native.mongo() as mongo:
        check_directory(admin);before=source_snapshot(admin,mongo)
        try:
            with admin.cursor() as cur:
                for name,locked in [(owner,True),(login,False)]:
                    cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:name',name=name)
                    if cur.fetchone()[0]:raise RuntimeError('El destino privado de prueba ya existe.')
                    cur.execute(f'CREATE USER {name} IDENTIFIED BY "{password}" DEFAULT TABLESPACE USERS QUOTA 80M ON USERS'+(' ACCOUNT LOCK' if locked else ''))
                    created.append(name)
                cur.execute(f'GRANT CREATE SESSION TO {login}')
            server_write(admin,dump,decrypted['identidades.dmp.aes'])
            print('Restaurando identidades en un destino aislado…',flush=True)
            native.datapump(admin,'IMPORT',dump,log,tag,target=owner,source=SOURCE,directory=DIRECTORY)
            if re.search(rb'ORA-[0-9]{5}',server_read(admin,log)):raise RuntimeError('Data Pump informó un error al recuperar identidades.')
            if native.oracle_snapshot(admin,owner,TABLES)!=metadata['rows'] or native.oracle_metadata(admin,owner,TABLES)!=metadata['structure']:
                raise RuntimeError('La recuperación privada difiere de los datos o estructura respaldados.')
            # Una recuperación nunca debe reactivar cookies ni leases anteriores.
            with admin.cursor() as cur:
                cur.execute(f'DELETE FROM {owner}.AUTH_SESSIONS');cur.execute(f'DELETE FROM {owner}.AUTH_JOBS')
            admin.commit()
            try:
                from scripts.identity_migration import apply_columns
            except ImportError:apply_columns=None
            if apply_columns:
                with admin.cursor() as cur:apply_columns(cur,owner)
            with admin.cursor() as cur:
                for table,rights in [('users','SELECT,INSERT,UPDATE'),('sessions','SELECT,INSERT,UPDATE,DELETE'),('attempts','SELECT,INSERT,UPDATE,DELETE'),('events','SELECT,INSERT'),('runs','SELECT,INSERT'),('jobs','SELECT,INSERT,UPDATE,DELETE'),('mutex','SELECT,UPDATE')]:
                    cur.execute(f'GRANT {rights} ON {owner}.auth_{table} TO {login}')
            config={'schema':owner,'user':login,'password':password,'dsn':os.environ['ORACLE_DSN']}
            env=dict(os.environ,BD2_AUTH_RESTORE_CONFIG=json.dumps(config))
            env['PYTHONIOENCODING']='utf-8'
            for name in list(env):
                if name in ['WEB_AUTH_CONFIG','WEB_DB_CONFIG','WEB_LOGIN_CONFIG'] or (name.startswith('BD2_') and 'PASSWORD' in name):env.pop(name,None)
            result=subprocess.run([sys.executable,'-m','scripts.comprobar_identidades_restauradas'],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode:
                try:report['error_aplicacion']=json.loads(result.stdout)
                except (ValueError,TypeError):report['error_aplicacion']={'stage':'salida_invalida'}
                raise RuntimeError('La aplicación no pudo autenticar sobre las identidades recuperadas.')
            report.update(json.loads(result.stdout));report.update(status='VERIFICADO',datos_y_estructura_iguales=True)
        except Exception:
            report['status']='FALLIDO'
            raise
        finally:
            report['destinos_eliminados']=False
            try:
                with admin.cursor() as cur:
                    for name in reversed(created):cur.execute(f'DROP USER {name} CASCADE')
                server_remove(admin,[dump,log])
                report['destinos_eliminados']=True
                report['origen_sin_cambios']=source_snapshot(admin,mongo)==before
                if not report['origen_sin_cambios']:report['status']='FALLIDO'
            finally:
                if not report['destinos_eliminados']:report['status']='FALLIDO'
                native.write_json(attempt/'restauracion.json',report)
        if not report['origen_sin_cambios']:raise RuntimeError('El origen cambió durante la prueba de recuperación privada.')
    native.write_json(path/'restauracion.json',report)
    manifest['status']='RESTAURACION_VERIFICADA';native.write_json(path/'manifiesto.json',manifest)
    print(json.dumps({'respaldo_privado':str(path),'status':manifest['status'],'tablas':len(TABLES),'origen_sin_cambios':True}),flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--verify');args=parser.parse_args()
    try:verify_package(args.verify) if args.verify else create_package()
    except Exception as exc:
        print('No se verificó el respaldo privado: '+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
