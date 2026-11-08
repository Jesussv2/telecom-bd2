"""Prueba de instalacion con objetos temporales propios; no usa datos del proyecto."""
import json
import os
from pathlib import Path
import sys
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.runtime import runtime_root
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
import oracledb
from pymongo import MongoClient
from pymongo.errors import OperationFailure

root = Path(__file__).resolve().parents[1]
runtime = runtime_root()
test_id = uuid.uuid4().hex[:8]
results = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'pruebas': {}}
password = os.environ['ORACLE_PASSWORD']

def command(name, args, stdin=None):
    exe = shutil.which(name)
    if not exe:
        raise RuntimeError('Herramienta no encontrada: ' + name)
    try:
        proc = subprocess.run([exe] + args, input=stdin, capture_output=True,
                              text=True, encoding='utf-8', errors='replace', timeout=180)
    except subprocess.TimeoutExpired:
        raise RuntimeError(name + ': tiempo de espera agotado') from None
    if proc.returncode:
        message = proc.stdout + proc.stderr
        for key, value in os.environ.items():
            if 'PASSWORD' in key and value:
                message = message.replace(value, '[REDACTED]')
        raise RuntimeError(name + ': ' + message[-4000:])

table = 'BD2_CHECK_' + test_id.upper()
restored = 'BD2_RESTORE_' + test_id.upper()
with oracledb.connect(user=os.environ['ORACLE_USER'], password=password, dsn=os.environ['ORACLE_DSN']) as conn:
    with conn.cursor() as cur:
        try:
            cur.execute(f'create table {table} (id NUMBER NOT NULL, nota VARCHAR2(50))')
            cur.execute(f'insert into {table} values (:1,:2)', [1, 'inicial'])
            cur.execute(f'update {table} set nota=:1 where id=:2', ['verificado', 1])
            cur.execute(f'insert into {table} values (:1,:2)', [2, 'temporal'])
            cur.execute(f'delete from {table} where id=:1', [2])
            conn.commit()
            cur.execute(f'select id,nota from {table}')
            assert cur.fetchall() == [(1, 'verificado')]
            results['pruebas']['oracle_crud'] = 'OK'
            dump = 'instalacion_' + test_id + '.dmp'
            login = 'TELECOM_OWNER/' + password + '@' + os.environ['ORACLE_DSN']
            command('expdp', [login, 'DIRECTORY=BD2_EXPORT_DIR', 'DUMPFILE='+dump,
                             'LOGFILE=export_'+test_id+'.log', 'TABLES='+table])
            results['pruebas']['oracle_expdp'] = 'OK'
            command('impdp', [login, 'DIRECTORY=BD2_EXPORT_DIR', 'DUMPFILE='+dump,
                             'LOGFILE=import_'+test_id+'.log', 'REMAP_TABLE='+table+':'+restored])
            cur.execute(f'select id,nota from {restored}')
            assert cur.fetchall() == [(1, 'verificado')]
            results['pruebas']['oracle_impdp'] = 'OK'
        finally:
            for name in [restored, table]:
                cur.execute('select count(*) from user_tables where table_name=:1', [name])
                if cur.fetchone()[0]:
                    cur.execute(f'drop table {name} purge')

db_name = 'telecom_operaciones'
probe = '_bd2_check_' + test_id
restore = '_bd2_restore_' + test_id
base = dict(host='127.0.0.1', port=27018, serverSelectionTimeoutMS=5000)
admin = MongoClient(**base, username='bd2_admin', password=os.environ['BD2_MONGO_ADMIN_PASSWORD'], authSource='admin')
app = MongoClient(**base, username='telecom_app', password=os.environ['MONGO_PASSWORD'], authSource=db_name)
reader = MongoClient(**base, username='telecom_lector', password=os.environ['BD2_MONGO_READER_PASSWORD'], authSource=db_name)
config_files = []
try:
    admin[db_name].create_collection(probe)
    coll = app[db_name][probe]
    coll.insert_one({'_id': 1, 'estado': 'inicial'})
    coll.update_one({'_id': 1}, {'$set': {'estado': 'verificado'}})
    coll.insert_one({'_id': 2})
    coll.delete_one({'_id': 2})
    assert coll.find_one({'_id': 1})['estado'] == 'verificado'
    results['pruebas']['mongo_crud'] = 'OK'
    assert reader[db_name][probe].count_documents({}) == 1
    for key, client in [('mongo_lector_sin_escritura', reader), ('mongo_sin_autenticacion_rechazado', MongoClient(**base))]:
        try:
            client[db_name][probe].insert_one({'_id': 3})
        except OperationFailure as exc:
            assert exc.code == 13
            results['pruebas'][key] = 'OK'
        else:
            raise AssertionError('Se permitio una escritura no autorizada: ' + key)
    backup_dir = runtime / 'pruebas'
    backup_dir.mkdir(exist_ok=True)
    archive = backup_dir / ('mongo_instalacion_' + test_id + '.archive')
    for tool, user, auth, secret, args in [
        ('mongodump', 'telecom_lector', db_name, os.environ['BD2_MONGO_READER_PASSWORD'], ['--db='+db_name, '--collection='+probe]),
        ('mongorestore', 'bd2_admin', 'admin', os.environ['BD2_MONGO_ADMIN_PASSWORD'], ['--nsFrom='+db_name+'.'+probe, '--nsTo='+db_name+'.'+restore]),
    ]:
        config = runtime / 'config' / ('temporary_'+test_id+'_'+tool+'.yml')
        config_files.append(config)
        config.write_text(json.dumps({'password': secret}), encoding='utf-8')
        command(tool, ['--config='+str(config), '--host=127.0.0.1', '--port=27018', '--username='+user,
                       '--authenticationDatabase='+auth, '--archive='+str(archive)] + args)
        config.unlink()
        results['pruebas'][tool] = 'OK'
    assert admin[db_name][restore].find_one({'_id': 1})['estado'] == 'verificado'
    results['pruebas']['mongo_restauracion_verificada'] = 'OK'
finally:
    for config in config_files:
        config.unlink(missing_ok=True)
    for name in [restore, probe]:
        admin[db_name].drop_collection(name)
    admin.close()
    app.close()
    reader.close()

(root / 'evidencias').mkdir(exist_ok=True)
(root / 'evidencias' / 'verificacion_instalacion.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
