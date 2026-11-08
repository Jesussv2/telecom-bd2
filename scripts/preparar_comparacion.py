"""Copia persistente y versionada para escritorio; no reemplaza el origen ni copias previas."""
import argparse
import json
import os
import secrets
import subprocess
import sys
import uuid
from datetime import datetime,timezone
from pathlib import Path
from app.runtime import runtime_root

from scripts import respaldos as backup
from scripts.desktop_config import PROFILE,load_profile,save_profile
from scripts.fingerprints import source_snapshot

ROOT=Path(__file__).resolve().parents[1]


def probe(config,readonly):
    env=dict(os.environ,TELECOM_DESKTOP_PROFILE=json.dumps(config),TELECOM_READONLY='1' if readonly else '0')
    for key in list(env):
        if key in ['ORACLE_PASSWORD','MONGO_PASSWORD','WEB_DB_CONFIG','WEB_AUTH_CONFIG','WEB_LOGIN_CONFIG'] or (key.startswith('BD2_') and 'PASSWORD' in key):
            env.pop(key,None)
    desktop_python=runtime_root()/'.venv/Scripts/python.exe'
    if not desktop_python.is_file():raise RuntimeError('Falta el entorno Python del escritorio.')
    result=subprocess.run([str(desktop_python),'-m','scripts.comprobar_comparacion'],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:raise RuntimeError('Falló la prueba de permisos/CRUD del escritorio ('+('consulta' if readonly else 'operador')+').')
    return json.loads(result.stdout)


def prepare(new=False):
    tag=uuid.uuid4().hex[:12];prefix='BD2_D_'+tag.upper();owner=prefix+'_B';db_name='telecom_desktop_'+tag
    folder=ROOT/'evidencias/comparacion_escritorio'/tag;folder.mkdir(parents=True)
    report={'estado':'EN_PROCESO','creado_utc':datetime.now(timezone.utc).isoformat(),'evidencia':str(folder)}
    created=[];mongo_created=False;config=None;published=False
    with backup.oracle(admin=True) as admin,backup.mongo() as client:
        before=source_snapshot(admin,client);backup.write_json(folder/'origen_antes.json',before)
        try:
            if PROFILE.exists() and not new:
                config=load_profile()
                report.update(reutilizada=True,oracle=config['schema'],mongodb=config['mongo_db'],tag=config['tag'])
                report['pruebas']=[probe(config,False),probe(config,True)]
            else:
                path=backup.package_path((ROOT/'exportaciones/ultimo_respaldo.txt').read_text(encoding='utf-8').strip())
                backup.verify_files(path)
                manifest=json.loads((path/'manifiesto.json').read_text(encoding='utf-8'))
                if manifest['estado']!='RESTAURACION_VERIFICADA' or manifest['origen_oracle']!='TELECOM_OWNER' or manifest['origen_mongo']!='telecom_operaciones':
                    raise RuntimeError('La copia requiere un respaldo certificado del proyecto.')
                expected=json.loads((path/'metadatos/oracle_datos.json').read_text(encoding='utf-8'))
                expected_mongo=json.loads((path/'metadatos/mongodb.json').read_text(encoding='utf-8'))
                current=backup.oracle_snapshot(admin,'TELECOM_OWNER');current_mongo=backup.mongo_snapshot(client['telecom_operaciones'])
                if any(current[name]!=expected[name] for name in backup.TABLES if name!='AUDITORIA_WEB') or any(current_mongo[name]!=expected_mongo[name] for name in backup.COLLECTIONS if name!='auditoria_web'):
                    raise RuntimeError('El respaldo está desactualizado. Ejecuta Respaldar-Y-Probar.cmd y vuelve a preparar la comparación.')
                passwords={role:'D'+secrets.token_hex(24) for role in ['O','R','B']}
                with admin.cursor() as cur:
                    for suffix in ['B','O','R']:
                        user=prefix+'_'+suffix
                        cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:name',name=user)
                        if cur.fetchone()[0]:raise RuntimeError('El destino ya existe; no se reutilizó ni sobrescribió.')
                        cur.execute(f'CREATE USER {user} IDENTIFIED BY "{passwords[suffix]}" DEFAULT TABLESPACE TELECOM_DATA QUOTA 80M ON TELECOM_DATA'+(' ACCOUNT LOCK' if suffix=='B' else ''))
                        created.append(user)
                        if suffix!='B':cur.execute(f'GRANT CREATE SESSION TO {user}')
                filename='restore_'+tag+'.dmp';logfile='restore_'+tag+'.log'
                backup.write_server_file(admin,path/'oracle/telecom.dmp',filename)
                print('Copiando Oracle para comparación…',flush=True)
                backup.datapump(admin,'IMPORT',filename,logfile,tag,target=owner)
                backup.read_server_file(admin,logfile,folder/'oracle_importacion.log');backup.check_pump_log(folder/'oracle_importacion.log')
                if backup.oracle_snapshot(admin,owner)!=expected:raise RuntimeError('La copia Oracle no coincide con el respaldo.')
                expected_meta=json.loads((path/'metadatos/oracle_estructura.json').read_text(encoding='utf-8'))
                if backup.oracle_metadata(admin,owner)!=expected_meta:raise RuntimeError('La estructura Oracle de comparación difiere del respaldo.')
                with admin.cursor() as cur:
                    for table in backup.TABLES:
                        rights='SELECT' if table in ['UBIGEO_PERU','AUDITORIA_WEB'] else 'SELECT,INSERT,UPDATE,DELETE'
                        cur.execute(f'GRANT {rights} ON {owner}.{table} TO {prefix}_O')
                        cur.execute(f'GRANT SELECT ON {owner}.{table} TO {prefix}_R')
                if db_name in client.list_database_names():raise RuntimeError('El destino MongoDB ya existe.')
                mongo_created=True
                print('Copiando MongoDB para comparación…',flush=True)
                backup.mongo_tool('mongorestore',['--archive='+str(path/'mongodb/telecom.archive.gz'),'--gzip','--nsInclude=telecom_operaciones.*','--nsFrom=telecom_operaciones.*','--nsTo='+db_name+'.*','--stopOnError'],folder/'mongo_importacion.log')
                if backup.mongo_snapshot(client[db_name])!=expected_mongo:raise RuntimeError('La copia MongoDB no coincide con el respaldo.')
                db=client[db_name]
                privileges=[{'resource':{'db':db_name,'collection':name},'actions':['find','insert','update','remove','listIndexes']} for name in backup.COLLECTIONS if name!='auditoria_web']
                privileges.extend([{'resource':{'db':db_name,'collection':'auditoria_web'},'actions':['find','listIndexes']},{'resource':{'db':db_name,'collection':''},'actions':['listCollections']}])
                db.command('createRole','desktop_operator',privileges=privileges,roles=[])
                db.command('createUser','desktop_operator',pwd=passwords['O'],roles=['desktop_operator'])
                db.command('createUser','desktop_reader',pwd=passwords['R'],roles=['read'])
                config={'tag':tag,'schema':owner,'mongo_db':db_name,'oracle_dsn':os.environ['ORACLE_DSN'],'respaldo':str(path),'creado_utc':report['creado_utc'],
                        'operator':{'oracle_user':prefix+'_O','oracle_password':passwords['O'],'mongo_user':'desktop_operator','mongo_password':passwords['O']},
                        'reader':{'oracle_user':prefix+'_R','oracle_password':passwords['R'],'mongo_user':'desktop_reader','mongo_password':passwords['R']}}
                report.update(reutilizada=False,oracle=owner,mongodb=db_name,tag=tag,respaldo=str(path))
                report['pruebas']=[probe(config,False),probe(config,True)]
            report['web_sin_acceso_a_copia']=backup.isolation_probe(config['schema'],config['mongo_db'])
            after=source_snapshot(admin,client);backup.write_json(folder/'origen_despues.json',after)
            if before!=after:raise RuntimeError('El origen cambió durante la preparación; no se activó un perfil nuevo.')
            if created:
                save_profile(config)
                published=True
            report.update(estado='VERIFICADO',origen_sin_cambios=True,perfil_cifrado=str(PROFILE),registros_negocio=sum(report['pruebas'][0]['counts'].values()))
        except Exception as exc:
            report['estado']='FALLIDO';report['error']=type(exc).__name__
            # Mensajes propios son públicos; errores de drivers no se vuelcan con credenciales.
            if isinstance(exc,RuntimeError):report['detalle']=str(exc)
            raise
        finally:
            if created and not published:
                if mongo_created:
                    db=client[db_name]
                    for user in ['desktop_operator','desktop_reader']:
                        if db.command('usersInfo',user)['users']:db.command('dropUser',user)
                    if db.command('rolesInfo','desktop_operator')['roles']:db.command('dropRole','desktop_operator')
                    client.drop_database(db_name)
                with admin.cursor() as cur:
                    for suffix in ['O','R','B']:
                        name=prefix+'_'+suffix
                        if name in created:cur.execute(f'DROP USER {name} CASCADE')
            backup.write_json(folder/'resultado.json',report)
    print(json.dumps(report,ensure_ascii=False),flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--new',action='store_true');args=parser.parse_args()
    try:prepare(args.new)
    except Exception:
        print('No se preparó la comparación. Consulta su evidencia; el perfil anterior se conserva.',file=sys.stderr)
        raise SystemExit(1) from None
