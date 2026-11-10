"""Dumps nativos y restauración aislada del proyecto; nunca sobrescribe el origen."""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from app.runtime import runtime_root

import oracledb
import pymongo
from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'TELECOM_OWNER'
DB = 'telecom_operaciones'
TABLES = ['CLIENTE', 'PLAN_SERVICIO', 'ESTACION_BASE', 'CONTRATO', 'ANTENA', 'EQUIPO',
          'LINEA', 'PAGO', 'SOLICITUD_ATENCION', 'UBIGEO_PERU', 'ESTACION_UBIGEO', 'AUDITORIA_WEB']
COLLECTIONS = ['consumos_servicio', 'mediciones_senal', 'registros_conexion', 'eventos_red',
               'logs_tecnicos', 'reportes_incidencia', 'auditoria_web']


def safe_error(value):
    text = str(value)
    for key, secret in os.environ.items():
        if ('PASSWORD' in key or key in ('WEB_DB_CONFIG', 'WEB_LOGIN_CONFIG')) and secret:
            text = text.replace(secret, '[OCULTO]')
    return text


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def plain(value):
    if hasattr(value, 'read'):
        value = value.read()
    if isinstance(value, datetime):
        return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return value


def digest_rows(rows):
    # Orden independiente de la ubicación física; conserva tipos BSON en MongoDB.
    lines = sorted(json.dumps(plain(row), sort_keys=True, ensure_ascii=False, default=str, separators=(',', ':')) for row in rows)
    return hashlib.sha256(('\n'.join(lines)).encode('utf-8')).hexdigest()


def oracle(user=None, password=None, admin=False):
    conn = oracledb.connect(user='SYS' if admin else user or os.environ['ORACLE_USER'],
                           password=os.environ['BD2_ORACLE_ADMIN_PASSWORD'] if admin else password or os.environ['ORACLE_PASSWORD'],
                           dsn=os.environ['ORACLE_DSN'], mode=oracledb.AUTH_MODE_SYSDBA if admin else oracledb.AUTH_MODE_DEFAULT,
                           tcp_connect_timeout=5)
    conn.call_timeout = 300000
    return conn


def mongo():
    return MongoClient('127.0.0.1', 27018, username='bd2_admin', password=os.environ['BD2_MONGO_ADMIN_PASSWORD'],
                       authSource='admin', serverSelectionTimeoutMS=5000, socketTimeoutMS=300000)


def command(tool, args, log=None):
    exe = shutil.which(tool)
    if not exe:
        raise RuntimeError('Herramienta no encontrada: ' + tool)
    result = subprocess.run([exe, *map(str, args)], capture_output=True, encoding='utf-8', errors='replace', timeout=300)
    output = safe_error(result.stdout + result.stderr)
    if log:
        log.write_text(output, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'{tool}: código {result.returncode}. ' + output[-2500:])
    return output


def mongo_tool(tool, args, log):
    # Archivo efímero dentro del perfil local; jamás se incluye en el paquete.
    config_folder = runtime_root()/'config'
    handle, filename = tempfile.mkstemp(prefix='backup_', suffix='.json', dir=config_folder)
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            json.dump({'password': os.environ['BD2_MONGO_ADMIN_PASSWORD']}, stream)
        return command(tool, ['--config=' + filename, '--host=127.0.0.1', '--port=27018', '--username=bd2_admin',
                              '--authenticationDatabase=admin', *args], log)
    finally:
        Path(filename).unlink(missing_ok=True)


def ident(name):
    if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,29}', name):
        raise ValueError('Identificador Oracle no permitido.')
    return name


def oracle_snapshot(conn, owner, tables=None):
    owner = ident(owner)
    result = {}
    with conn.cursor() as cur:
        for table in TABLES if tables is None else tables:
            table = ident(table)
            cur.execute(f'SELECT * FROM {owner}.{table}')
            names = [col[0].lower() for col in cur.description]
            rows = [dict(zip(names, plain(row))) for row in cur]
            result[table] = {'filas': len(rows), 'sha256_datos': digest_rows(rows)}
    return result


def oracle_metadata(conn, owner, expected_tables=None):
    """Compara semántica; ignora nombres internos generados y estadísticas físicas."""
    owner = ident(owner)
    with conn.cursor() as cur:
        cur.execute('SELECT table_name FROM all_tables WHERE owner=:owner', owner=owner)
        tables = sorted(row[0] for row in cur)
        if tables != sorted(TABLES if expected_tables is None else expected_tables):
            raise RuntimeError('Objetos de tabla inesperados en ' + owner + ': ' + ','.join(tables))
        cur.execute('SELECT table_name,column_name,data_type,data_length,data_precision,data_scale,nullable,char_used,char_length,identity_column FROM all_tab_columns WHERE owner=:owner ORDER BY table_name,column_id', owner=owner)
        columns = [list(row) for row in cur]
        cur.execute('SELECT c.table_name,c.constraint_name,c.constraint_type,c.search_condition_vc,c.r_owner,r.table_name,c.r_constraint_name,c.delete_rule,c.status,c.deferrable,c.deferred,c.validated FROM all_constraints c LEFT JOIN all_constraints r ON r.owner=c.r_owner AND r.constraint_name=c.r_constraint_name WHERE c.owner=:owner', owner=owner)
        constraints = []
        for table, name, kind, condition, ref_owner, ref_table, ref_name, rule, status, deferrable, deferred, validated in cur.fetchall():
            cur.execute('SELECT column_name FROM all_cons_columns WHERE owner=:owner AND constraint_name=:name ORDER BY position', owner=owner, name=name)
            cols = [row[0] for row in cur]
            ref_cols = []
            if ref_name:
                if ref_owner != owner:
                    raise RuntimeError('La FK restaurada apunta fuera del esquema: ' + table)
                cur.execute('SELECT column_name FROM all_cons_columns WHERE owner=:owner AND constraint_name=:name ORDER BY position', owner=ref_owner, name=ref_name)
                ref_cols = [row[0] for row in cur]
            constraints.append([table, kind, condition, cols, ref_table, ref_cols, rule, status, deferrable, deferred, validated])
        cur.execute('SELECT index_name,table_name,uniqueness,index_type,status FROM all_indexes WHERE owner=:owner', owner=owner)
        indexes = []
        for name, table, unique, kind, status in cur.fetchall():
            # Los índices de LOB son implementación del almacenamiento, no índices de consulta.
            if kind == 'LOB':
                continue
            cur.execute('SELECT column_name,descend FROM all_ind_columns WHERE index_owner=:owner AND index_name=:name ORDER BY column_position', owner=owner, name=name)
            indexes.append([table, unique, kind, status, [list(row) for row in cur]])
        cur.execute('SELECT table_name,column_name,generation_type FROM all_tab_identity_cols WHERE owner=:owner ORDER BY table_name,column_name', owner=owner)
        identities = [list(row) for row in cur]
        cur.execute("SELECT object_type,object_name,status FROM all_objects WHERE owner=:owner AND object_type IN ('VIEW','TRIGGER','PROCEDURE','FUNCTION','PACKAGE','TYPE') ORDER BY object_type,object_name", owner=owner)
        programs = [list(row) for row in cur]
    order = lambda rows: sorted(rows, key=lambda row: json.dumps(row, sort_keys=True, default=str))
    return {'tablas': tables, 'columnas': columns, 'restricciones': order(constraints), 'indices': order(indexes),
            'identidades': identities, 'programas': programs}


def mongo_snapshot(db):
    actual = sorted(db.list_collection_names())
    if actual != sorted(COLLECTIONS):
        raise RuntimeError('Colecciones inesperadas en ' + db.name + ': ' + ','.join(actual))
    result = {}
    for name in COLLECTIONS:
        rows = json.loads(json_util.dumps(list(db[name].find()), json_options=json_util.CANONICAL_JSON_OPTIONS))
        indexes = []
        for index in db[name].list_indexes():
            item = dict(index)
            item['key'] = [list(pair) for pair in item['key'].items()]  # El orden compuesto sí importa.
            item.pop('ns', None)
            indexes.append(item)
        result[name] = {'documentos': len(rows), 'sha256_datos': digest_rows(rows),
                        'opciones': db[name].options(), 'indices': sorted(indexes, key=lambda index: index['name'])}
    return result


def security(owner_conn, client):
    with owner_conn.cursor() as cur:
        cur.execute('SELECT grantee,table_name,privilege,grantable FROM user_tab_privs_made ORDER BY grantee,table_name,privilege')
        grants = [list(row) for row in cur]
        cur.execute('SELECT privilege,admin_option FROM user_sys_privs ORDER BY privilege')
        owner_privileges = [list(row) for row in cur]
    db = client[DB]
    roles = db.command('rolesInfo', [{'role': name, 'db': DB} for name in ['telecom_web_operador', 'telecom_web_lector']], showPrivileges=True)['roles']
    users = db.command('usersInfo', [{'user': name, 'db': DB} for name in ['telecom_app', 'telecom_lector']], showCredentials=False)['users']
    return {'oracle': {'propietario': SOURCE, 'privilegios_propietario': owner_privileges, 'permisos_objetos': grants},
            'mongo': {'roles': [{key: role[key] for key in ['role', 'db', 'privileges', 'roles']} for role in roles],
                      'usuarios': [{key: user[key] for key in ['user', 'db', 'roles']} for user in users]},
            'claves_incluidas': False}


def datapump(conn, operation, filename, logfile, tag, target=None, scn=None, source=SOURCE, directory='BD2_EXPORT_DIR'):
    """API oficial de Data Pump; las claves solo viajan en la conexión del driver."""
    handle = None
    source, directory = ident(source), ident(directory)
    try:
        with conn.cursor() as cur:
            handle = cur.callfunc('DBMS_DATAPUMP.OPEN', int, keyword_parameters={
                'operation': operation, 'job_mode': 'SCHEMA', 'job_name': ('BD2_E_' if operation == 'EXPORT' else 'BD2_I_') + tag.upper()})
            cur.execute('BEGIN DBMS_DATAPUMP.ADD_FILE(:h,:file,:directory,filetype=>DBMS_DATAPUMP.KU$_FILE_TYPE_DUMP_FILE); END;', h=handle, file=filename, directory=directory)
            cur.execute('BEGIN DBMS_DATAPUMP.ADD_FILE(:h,:file,:directory,filetype=>DBMS_DATAPUMP.KU$_FILE_TYPE_LOG_FILE); END;', h=handle, file=logfile, directory=directory)
            cur.callproc('DBMS_DATAPUMP.METADATA_FILTER', [handle, 'SCHEMA_EXPR', "IN ('" + source + "')"])
            if operation == 'EXPORT':
                cur.callproc('DBMS_DATAPUMP.METADATA_FILTER', [handle, 'EXCLUDE_PATH_EXPR', "IN ('USER','GRANT')"])
                if scn is not None:
                    cur.callproc('DBMS_DATAPUMP.SET_PARAMETER', [handle, 'FLASHBACK_SCN', scn])
            if target:
                cur.callproc('DBMS_DATAPUMP.METADATA_REMAP', [handle, 'REMAP_SCHEMA', source, ident(target)])
            cur.callproc('DBMS_DATAPUMP.START_JOB', [handle])
            state = cur.var(str, 30)
            cur.callproc('DBMS_DATAPUMP.WAIT_FOR_JOB', [handle, state])
            handle = None  # WAIT_FOR_JOB ya separó la sesión del trabajo.
            if state.getvalue() != 'COMPLETED':
                raise RuntimeError('Data Pump no terminó correctamente: ' + str(state.getvalue()))
            return state.getvalue()
    finally:
        if handle is not None:
            try:
                with conn.cursor() as cur:
                    cur.callproc('DBMS_DATAPUMP.STOP_JOB', keyword_parameters={'handle': handle, 'immediate': 1, 'keep_master': 0})
            except oracledb.Error:
                pass


def read_server_file(conn, filename, destination):
    if not re.fullmatch(r'[a-zA-Z0-9_]+\.(dmp|log)', filename):
        raise ValueError('Nombre de archivo Oracle no permitido.')
    with conn.cursor() as cur:
        cur.execute("SELECT BFILENAME('BD2_EXPORT_DIR',:name) FROM dual", name=filename)
        lob = cur.fetchone()[0]
        lob.open()
        try:
            with destination.open('wb') as stream:
                offset = 1
                while offset <= lob.size():
                    block = lob.read(offset, 1024 * 1024)
                    stream.write(block)
                    offset += len(block)
        finally:
            lob.close()


def write_server_file(conn, source, filename):
    if not re.fullmatch(r'restore_[a-f0-9]{12}\.dmp', filename):
        raise ValueError('Solo se pueden crear archivos de restauración con identificador nuevo.')
    data = conn.createlob(oracledb.DB_TYPE_BLOB)
    try:
        with source.open('rb') as stream:
            offset = 1
            while block := stream.read(1024 * 1024):
                data.write(block, offset)
                offset += len(block)
        with conn.cursor() as cur:
            cur.execute('''DECLARE
              f UTL_FILE.FILE_TYPE;
              contents BLOB := :data;
              pos PLS_INTEGER := 1;
              n PLS_INTEGER;
            BEGIN
              f := UTL_FILE.FOPEN('BD2_EXPORT_DIR',:name,'wb',32767);
              WHILE pos <= DBMS_LOB.GETLENGTH(contents) LOOP
                n := LEAST(32767,DBMS_LOB.GETLENGTH(contents)-pos+1);
                UTL_FILE.PUT_RAW(f,DBMS_LOB.SUBSTR(contents,n,pos),TRUE);
                pos := pos+n;
              END LOOP;
              UTL_FILE.FCLOSE(f);
            EXCEPTION WHEN OTHERS THEN
              IF UTL_FILE.IS_OPEN(f) THEN UTL_FILE.FCLOSE(f); END IF;
              RAISE;
            END;''', data=data, name=filename)
    finally:
        # Los LOB temporales se liberan al perder la referencia/cerrar la conexión.
        # LOB.close() cierra un LOB abierto explícitamente; aquí no se abrió.
        del data


def check_pump_log(path):
    text = path.read_text(encoding='utf-8', errors='replace')
    codes = sorted(set(re.findall(r'ORA-[0-9]{5}', text)))
    if codes:
        raise RuntimeError('Data Pump informó errores: ' + ', '.join(codes) + '. Consultar ' + path.name)


def package_path(value, create=False):
    path = Path(value).resolve()
    if not path.is_relative_to((ROOT / 'exportaciones').resolve()):
        raise ValueError('El paquete debe estar dentro de exportaciones del proyecto.')
    if create:
        path.mkdir(parents=True, exist_ok=False)
        for folder in ['oracle', 'mongodb', 'metadatos', 'verificacion']:
            (path / folder).mkdir()
    return path


def export_package(path):
    path = package_path(path, True)
    tag = uuid.uuid4().hex[:12]
    dump = 'telecom_' + tag + '.dmp'
    log = 'export_' + tag + '.log'
    mongo_locked = False
    with oracle(admin=True) as admin, oracle() as conn, mongo() as client:
        # Evita intervenir sobre un bloqueo de respaldo ajeno.
        current = client.admin.command('currentOp')
        if current.get('fsyncLock'):
            raise RuntimeError('MongoDB ya está bloqueado por otro proceso; no se modificó ese bloqueo.')
        try:
            with conn.cursor() as cur:
                for table in TABLES:
                    cur.execute('LOCK TABLE ' + table + ' IN SHARE MODE NOWAIT')
            client.admin.command({'fsync': 1, 'lock': True})
            mongo_locked = True
            print('Escrituras del proyecto bloqueadas durante la captura.', flush=True)
            before = oracle_snapshot(conn, SOURCE)
            metadata = oracle_metadata(conn, SOURCE)
            documents = mongo_snapshot(client[DB])
            permissions = security(conn, client)
            with admin.cursor() as cur:
                cur.execute('SELECT current_scn FROM v$database')
                scn = cur.fetchone()[0]
            write_json(path / 'metadatos/oracle_datos.json', before)
            write_json(path / 'metadatos/oracle_estructura.json', metadata)
            write_json(path / 'metadatos/mongodb.json', documents)
            write_json(path / 'metadatos/seguridad_sin_claves.json', permissions)
            with oracle() as export_conn:
                print('Exportando esquema Oracle con Data Pump…', flush=True)
                datapump(export_conn, 'EXPORT', dump, log, tag, scn=scn)
            read_server_file(conn, dump, path / 'oracle/telecom.dmp')
            read_server_file(conn, log, path / 'oracle/exportacion.log')
            check_pump_log(path / 'oracle/exportacion.log')
            print('Exportando MongoDB con mongodump…', flush=True)
            mongo_tool('mongodump', ['--db=' + DB, '--archive=' + str(path / 'mongodb/telecom.archive.gz'), '--gzip'], path / 'mongodb/exportacion.log')
            if oracle_snapshot(conn, SOURCE) != before or mongo_snapshot(client[DB]) != documents:
                raise RuntimeError('El origen cambió durante el respaldo; el paquete no se certificó.')
        finally:
            if mongo_locked:
                client.admin.command('fsyncUnlock')
            conn.rollback()
    manifest = {'formato': 1, 'creado_utc': datetime.now(timezone.utc).isoformat(), 'tag': tag,
                'origen_oracle': SOURCE, 'origen_mongo': DB, 'oracle_scn': scn,
                'estado': 'EXPORTADO_PENDIENTE_RESTAURACION', 'credenciales_incluidas': False,
                'filas_negocio_oracle': sum(before[name]['filas'] for name in TABLES[:9]),
                'documentos_negocio_mongo': sum(documents[name]['documentos'] for name in COLLECTIONS[:6]),
                'tablas_oracle': len(before), 'colecciones_mongo': len(documents)}
    write_json(path / 'manifiesto.json', manifest)
    seal(path)
    print('Exportación terminada: ' + str(path), flush=True)


def seal(path):
    if any(not file.resolve().is_relative_to(path.resolve()) for file in path.rglob('*')):
        raise RuntimeError('El paquete contiene enlaces que salen de su directorio.')
    files = {file.relative_to(path).as_posix(): {'bytes': file.stat().st_size, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
             for file in sorted(path.rglob('*')) if file.is_file() and file.name != 'SHA256.json'}
    write_json(path / 'SHA256.json', files)


def verify_files(path):
    records = json.loads((path / 'SHA256.json').read_text(encoding='utf-8'))
    required = {'manifiesto.json', 'oracle/telecom.dmp', 'mongodb/telecom.archive.gz',
                'metadatos/oracle_datos.json', 'metadatos/oracle_estructura.json',
                'metadatos/mongodb.json', 'metadatos/seguridad_sin_claves.json'}
    if not required.issubset(records):
        raise RuntimeError('Faltan archivos obligatorios en el manifiesto de integridad.')
    for name, entry in records.items():
        file = (path / name).resolve()
        if not file.is_relative_to(path) or not file.is_file():
            raise RuntimeError('Archivo no permitido o ausente: ' + name)
        if file.stat().st_size != entry['bytes'] or hashlib.sha256(file.read_bytes()).hexdigest() != entry['sha256']:
            raise RuntimeError('Integridad incorrecta: ' + name)
    return len(records)


def restore_package(path):
    path = package_path(path)
    verified_files = verify_files(path)
    manifest = json.loads((path / 'manifiesto.json').read_text(encoding='utf-8'))
    tag = uuid.uuid4().hex[:12]
    target = ident('BD2_R_' + tag.upper())
    target_db = 'telecom_restore_' + tag
    password = 'R' + secrets.token_hex(24)
    dump = 'restore_' + tag + '.dmp'
    logfile = 'restore_' + tag + '.log'
    expected_data = json.loads((path / 'metadatos/oracle_datos.json').read_text(encoding='utf-8'))
    expected_meta = json.loads((path / 'metadatos/oracle_estructura.json').read_text(encoding='utf-8'))
    expected_mongo = json.loads((path / 'metadatos/mongodb.json').read_text(encoding='utf-8'))
    report = {'inicio_utc': datetime.now(timezone.utc).isoformat(), 'oracle_destino': target, 'mongo_destino': target_db,
              'integridad_archivos': verified_files, 'estado': 'EN_PROCESO', 'origen_sobrescrito': False}
    attempt = path / 'verificacion' / ('intento_' + tag)
    attempt.mkdir(exist_ok=False)
    write_json(attempt / 'restauracion.json', report)
    created_user = False
    with oracle(admin=True) as admin, oracle() as source, mongo() as client:
        source_data = oracle_snapshot(source, SOURCE)
        source_mongo = mongo_snapshot(client[DB])
        source_permissions = security(source, client)
        try:
            with admin.cursor() as cur:
                cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:name', name=target)
                if cur.fetchone()[0] or target_db in client.list_database_names():
                    raise RuntimeError('El destino ya existe. No se sobrescribió.')
                cur.execute(f'CREATE USER {target} IDENTIFIED BY "{password}" DEFAULT TABLESPACE TELECOM_DATA TEMPORARY TABLESPACE TEMP QUOTA 64M ON TELECOM_DATA')
                created_user = True
                cur.execute(f'GRANT CREATE SESSION,CREATE TABLE,CREATE SEQUENCE,CREATE VIEW,CREATE PROCEDURE,CREATE TRIGGER TO {target}')
                cur.execute(f'GRANT READ,WRITE ON DIRECTORY BD2_EXPORT_DIR TO {target}')
            write_server_file(admin, path / 'oracle/telecom.dmp', dump)
            print('Restaurando Oracle en ' + target + '…', flush=True)
            with oracle(target, password) as restored:
                datapump(restored, 'IMPORT', dump, logfile, tag, target=target)
                read_server_file(restored, logfile, attempt / 'oracle_importacion.log')
                check_pump_log(attempt / 'oracle_importacion.log')
                restored_data = oracle_snapshot(restored, target)
                restored_meta = oracle_metadata(restored, target)
                if restored_data != expected_data:
                    raise RuntimeError('Los datos Oracle restaurados difieren del respaldo.')
                if restored_meta != expected_meta:
                    write_json(attempt / 'oracle_estructura_restaurada.json', restored_meta)
                    raise RuntimeError('La estructura Oracle restaurada difiere del respaldo.')
                oracle_checks = oracle_probe(restored, target)
                if oracle_snapshot(restored, target) != expected_data:
                    raise RuntimeError('La prueba dejó datos temporales en el destino Oracle.')
            print('Restaurando MongoDB en ' + target_db + '…', flush=True)
            mongo_tool('mongorestore', ['--archive=' + str(path / 'mongodb/telecom.archive.gz'), '--gzip',
                       '--nsInclude=' + DB + '.*', '--nsFrom=' + DB + '.*', '--nsTo=' + target_db + '.*', '--stopOnError'], attempt / 'mongo_importacion.log')
            restored_mongo = mongo_snapshot(client[target_db])
            if restored_mongo != expected_mongo:
                write_json(attempt / 'mongodb_restaurado.json', restored_mongo)
                raise RuntimeError('Los datos, validadores o índices MongoDB restaurados difieren del respaldo.')
            mongo_checks = mongo_probe(client, target_db)
            if mongo_snapshot(client[target_db]) != expected_mongo:
                raise RuntimeError('La prueba dejó datos temporales en el destino MongoDB.')
            if oracle_snapshot(source, SOURCE) != source_data or mongo_snapshot(client[DB]) != source_mongo or security(source, client) != source_permissions:
                raise RuntimeError('El origen o sus permisos cambiaron durante la prueba; revisar antes de certificar.')
            with admin.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM dba_tab_privs WHERE owner=:target AND grantee IN ('TELECOM_APP','TELECOM_LECTOR','PUBLIC')", target=target)
                if cur.fetchone()[0]:
                    raise RuntimeError('La copia restaurada concedió acceso a una cuenta de aplicación o PUBLIC.')
            isolation_checks = isolation_probe(target, target_db)
            report.update(estado='VERIFICADO', fin_utc=datetime.now(timezone.utc).isoformat(),
                          datos_oracle_iguales=True, estructura_oracle_igual=True, datos_y_estructura_mongo_iguales=True,
                          origen_y_permisos_sin_cambios=True, pruebas_oracle=oracle_checks, pruebas_mongo=mongo_checks,
                          filas_oracle=sum(item['filas'] for item in restored_data.values()),
                          documentos_mongo=sum(item['documentos'] for item in restored_mongo.values()))
            report['aislamiento_permisos'] = isolation_checks
        except Exception as exc:
            report.update(estado='FALLIDO', error=safe_error(exc))
            raise
        finally:
            if created_user:
                with admin.cursor() as cur:
                    cur.execute(f'ALTER USER {target} ACCOUNT LOCK')
                    cur.execute("SELECT privilege FROM dba_tab_privs WHERE grantee=:target AND table_name='BD2_EXPORT_DIR' AND privilege IN ('READ','WRITE')", target=target)
                    for privilege, in cur.fetchall():
                        cur.execute(f'REVOKE {privilege} ON DIRECTORY BD2_EXPORT_DIR FROM {target}')
            report['cuenta_oracle_destino_bloqueada'] = created_user
            write_json(attempt / 'restauracion.json', report)
    # Un intento fallido conserva la certificación previa y sus archivos intactos.
    write_json(path / 'verificacion/restauracion.json', report)
    for name in ['oracle_importacion.log', 'mongo_importacion.log']:
        shutil.copyfile(attempt / name, path / 'verificacion' / name)
    manifest['estado'] = 'RESTAURACION_VERIFICADA'
    manifest['restauracion_utc'] = report['fin_utc']
    manifest['destinos_prueba'] = {'oracle': target, 'mongo': target_db}
    write_json(path / 'manifiesto.json', manifest)
    seal(path)
    print('Restauración verificada; copias aisladas conservadas y cuenta Oracle bloqueada.', flush=True)


def oracle_probe(conn, owner):
    """Comprueba identity, DML y restricciones; revierte todos los datos de prueba."""
    checks = []
    with conn.cursor() as cur:
        try:
            cur.execute(f'SELECT MAX(id_cliente) FROM {owner}.CLIENTE')
            maximum = cur.fetchone()[0]
            out = cur.var(int)
            document = str(80000000 + secrets.randbelow(10000000))
            cur.execute(f"INSERT INTO {owner}.CLIENTE(tipo_documento,numero_documento,nombre,estado) VALUES ('DNI',:doc,'Restauración temporal','ACTIVO') RETURNING id_cliente INTO :id", doc=document, id=out)
            key = out.getvalue()[0]
            if key <= maximum:
                raise RuntimeError('La identidad restaurada no avanzó más allá de los datos existentes.')
            cur.execute(f'UPDATE {owner}.CLIENTE SET nombre=:name WHERE id_cliente=:key', name='Restauración verificada', key=key)
            cur.execute(f'SELECT nombre FROM {owner}.CLIENTE WHERE id_cliente=:key', key=key)
            assert cur.fetchone()[0] == 'Restauración verificada'
            cur.execute(f'DELETE FROM {owner}.CLIENTE WHERE id_cliente=:key', key=key)
            checks.append('Identity y CRUD en destino; rollback de los datos temporales')
            for sql, args, expected in [
                (f"INSERT INTO {owner}.CLIENTE(tipo_documento,numero_documento,nombre,estado) VALUES ('DNI',:doc,'Duplicado','ACTIVO')", {'doc': '40000001'}, 1),
                (f"UPDATE {owner}.PAGO SET monto=-1 WHERE id_pago=1", {}, 2290),
                (f"UPDATE {owner}.LINEA SET id_contrato=999999999 WHERE id_linea=1", {}, 2291),
            ]:
                if expected == 1:
                    cur.execute(f'SELECT numero_documento FROM {owner}.CLIENTE WHERE tipo_documento=\'DNI\' FETCH FIRST 1 ROW ONLY')
                    args['doc'] = cur.fetchone()[0]
                try:
                    cur.execute(sql, args)
                except oracledb.IntegrityError as exc:
                    assert exc.args[0].code == expected
                else:
                    raise RuntimeError('No se aplicó una restricción restaurada.')
            checks += ['UNIQUE conservado', 'CHECK conservado', 'FK conservada dentro del esquema destino']
        finally:
            conn.rollback()
    return checks


def mongo_probe(client, dbname):
    from bson import ObjectId
    from pymongo.errors import WriteError
    db = client[dbname]
    with client.start_session() as session:
        session.start_transaction()
        try:
            row = db.logs_tecnicos.find_one(session=session)
            row['_id'] = ObjectId()
            db.logs_tecnicos.insert_one(row, session=session)
            db.logs_tecnicos.update_one({'_id': row['_id']}, {'$set': {'mensaje': 'Restauración verificada'}}, session=session)
            assert db.logs_tecnicos.find_one({'_id': row['_id']}, session=session)['mensaje'] == 'Restauración verificada'
            db.logs_tecnicos.delete_one({'_id': row['_id']}, session=session)
        finally:
            session.abort_transaction()
    try:
        db.logs_tecnicos.insert_one({'_id': ObjectId(), 'mensaje': 'Falta el resto de campos'})
    except WriteError as exc:
        assert exc.code == 121
    else:
        raise RuntimeError('El validador restaurado permitió un documento inválido.')
    return ['CRUD transaccional en destino; transacción abortada', 'Validación estricta conservada']


def isolation_probe(owner, dbname):
    from pymongo.errors import OperationFailure
    checks = []
    configs = json.loads(os.environ['WEB_DB_CONFIG'])
    for role in ['operator', 'reader']:
        config = configs[role]
        with oracle(config['oracle_user'], config['oracle_password']) as conn, conn.cursor() as cur:
            try:
                cur.execute(f'SELECT COUNT(*) FROM {ident(owner)}.CLIENTE')
            except oracledb.Error as exc:
                assert exc.args[0].code in (942, 1031, 41900)
            else:
                raise RuntimeError('Una cuenta de aplicación pudo leer el esquema de prueba.')
        with MongoClient('127.0.0.1', 27018, username=config['mongo_user'], password=config['mongo_password'], authSource=DB, serverSelectionTimeoutMS=5000) as client:
            try:
                client[dbname].logs_tecnicos.find_one()
            except OperationFailure as exc:
                assert exc.code == 13
            else:
                raise RuntimeError('Una cuenta de aplicación pudo leer la base de prueba.')
        checks.append(role + ': acceso a destinos de prueba rechazado en ambos motores')
    return checks


def capture_sql(conn, destination):
    parts = ['-- DDL del esquema respaldado; no ejecutar sobre las tablas existentes.\n']
    with conn.cursor() as cur:
        cur.execute("BEGIN DBMS_METADATA.SET_TRANSFORM_PARAM(DBMS_METADATA.SESSION_TRANSFORM,'SQLTERMINATOR',TRUE); END;")
        for table in TABLES:
            cur.execute("SELECT DBMS_METADATA.GET_DDL('TABLE',:name,:owner) FROM dual", name=table, owner=SOURCE)
            parts.append(plain(cur.fetchone()[0]))
        cur.execute("SELECT index_name FROM user_indexes WHERE index_type<>'LOB' AND index_name NOT IN (SELECT index_name FROM user_constraints WHERE index_name IS NOT NULL) ORDER BY index_name")
        for name, in cur.fetchall():
            cur.execute("SELECT DBMS_METADATA.GET_DDL('INDEX',:name,:owner) FROM dual", name=name, owner=SOURCE)
            parts.append(plain(cur.fetchone()[0]))
    destination.write_text('\n\n'.join(parts), encoding='utf-8')


def finalize_package(path):
    path = package_path(path)
    verify_files(path)
    manifest = json.loads((path / 'manifiesto.json').read_text(encoding='utf-8'))
    report = json.loads((path / 'verificacion/restauracion.json').read_text(encoding='utf-8'))
    if manifest['estado'] != 'RESTAURACION_VERIFICADA' or report['estado'] != 'VERIFICADO':
        raise RuntimeError('Solo se empaquetan respaldos con restauración verificada.')
    with oracle() as conn, mongo() as client:
        expected = json.loads((path / 'metadatos/oracle_estructura.json').read_text(encoding='utf-8'))
        if oracle_metadata(conn, SOURCE) != expected:
            raise RuntimeError('El esquema cambió; no se adjuntó un DDL distinto al respaldo.')
        capture_sql(conn, path / 'oracle/esquema_y_indices.sql')
        manifest['versiones'] = {'oracle_servidor': conn.version, 'mongodb_servidor': client.server_info()['version'],
                                'python': sys.version.split()[0], 'python_oracledb': oracledb.__version__, 'pymongo': pymongo.version,
                                'mongodump': command('mongodump', ['--version']).splitlines()[0],
                                'mongorestore': command('mongorestore', ['--version']).splitlines()[0]}
    permissions = json.loads((path / 'metadatos/seguridad_sin_claves.json').read_text(encoding='utf-8'))
    grants = ['-- Aplicar después de crear usuarios y restaurar tablas en un entorno nuevo.\n-- No contiene contraseñas ni crea usuarios.\n']
    allowed = {'SELECT', 'INSERT', 'UPDATE', 'DELETE'}
    for grantee, table, privilege, grantable in permissions['oracle']['permisos_objetos']:
        if grantee in ('TELECOM_APP', 'TELECOM_LECTOR') and table in TABLES and privilege in allowed:
            grants.append(f'GRANT {privilege} ON {SOURCE}.{ident(table)} TO {ident(grantee)}' + (' WITH GRANT OPTION' if grantable == 'YES' else '') + ';')
    (path / 'oracle/permisos_sin_claves.sql').write_text('\n'.join(grants) + '\n', encoding='utf-8')
    js = '''// Ejecutar manualmente solo en el entorno que se está recuperando.
// Solicita claves nuevas si faltan usuarios; no contiene las claves del equipo de origen.
const base = db.getSiblingDB("telecom_operaciones");
const security = __SECURITY__;
for (const role of security.roles) {
  const exists = base.runCommand({rolesInfo:role.role}).roles.length > 0;
  const command = {privileges:role.privileges, roles:role.roles};
  command[exists ? 'updateRole' : 'createRole'] = role.role;
  const result = base.runCommand(command);
  if (!result.ok) throw new Error('No se pudo configurar el rol '+role.role);
}
for (const user of security.usuarios) {
  const exists = base.runCommand({usersInfo:user.user}).users.length > 0;
  if (exists) base.updateUser(user.user,{roles:user.roles});
  else { print('Nueva clave para '+user.user); base.createUser({user:user.user,pwd:passwordPrompt(),roles:user.roles}); }
}
'''.replace('__SECURITY__', json.dumps(permissions['mongo'], ensure_ascii=False, indent=2))
    (path / 'mongodb/seguridad_sin_claves.js').write_text(js, encoding='utf-8')
    shutil.copyfile(ROOT / 'docs/RESPALDOS_Y_RESTAURACION.md', path / 'LEEME.md')
    write_json(path / 'manifiesto.json', manifest)
    # Comprobación final: ninguna clave activa debe terminar en el paquete.
    secret_values = [value for key, value in os.environ.items() if 'PASSWORD' in key and len(value) >= 8]
    for config in json.loads(os.environ.get('WEB_DB_CONFIG', '{}')).values():
        secret_values.extend(value for key, value in config.items() if 'password' in key and len(value) >= 8)
    for user in json.loads(os.environ.get('WEB_LOGIN_CONFIG', '{}')).values():
        secret_values.append(user['password'])
    for file in path.rglob('*'):
        if file.is_file():
            content = file.read_bytes()
            if any(secret.encode('utf-8') in content for secret in secret_values):
                raise RuntimeError('Se detectó una credencial en un archivo del paquete; no se creó el ZIP.')
    manifest['comprobacion_claves_activas'] = 'NINGUNA_EN_ARCHIVOS'
    write_json(path / 'manifiesto.json', manifest)
    seal(path)
    verify_files(path)
    archive = Path(shutil.make_archive(str(path), 'zip', root_dir=path))
    with zipfile.ZipFile(archive) as zipped:
        if zipped.testzip() is not None:
            raise RuntimeError('Error de integridad del ZIP.')
        records = json.loads((path / 'SHA256.json').read_text(encoding='utf-8'))
        for name, entry in records.items():
            if hashlib.sha256(zipped.read(name)).hexdigest() != entry['sha256']:
                raise RuntimeError('Un archivo del ZIP no coincide con el manifiesto: ' + name)
    archive_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256.txt').write_text(archive_hash + '  ' + archive.name + '\n', encoding='utf-8')
    evidence = ROOT / 'evidencias/respaldos'
    evidence.mkdir(exist_ok=True)
    write_json(evidence / 'ultima_restauracion.json', {'paquete': str(path), 'zip': str(archive), 'zip_bytes': archive.stat().st_size,
               'sha256_zip': archive_hash, 'manifiesto': manifest, 'restauracion': report})
    (ROOT / 'exportaciones/ultimo_respaldo.txt').write_text(str(path) + '\n', encoding='utf-8')
    print('ZIP verificado: ' + str(archive), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['export', 'restore', 'verify-files', 'package'])
    parser.add_argument('--package', required=True)
    args = parser.parse_args()
    if args.action == 'export':
        export_package(args.package)
    elif args.action == 'restore':
        restore_package(args.package)
    elif args.action == 'package':
        finalize_package(args.package)
    else:
        print('Archivos verificados: ' + str(verify_files(package_path(args.package))))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit(safe_error(exc)) from None
