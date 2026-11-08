"""Crea, valida y elimina únicamente los destinos efímeros de esta ejecución."""
import argparse
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
import unicodedata
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

import oracledb
from pymongo import MongoClient
from pymongo.errors import OperationFailure

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def digest(rows):
    def plain(value):
        if hasattr(value, 'read'):
            return value.read()
        if isinstance(value, (list, tuple)):
            return [plain(item) for item in value]
        if isinstance(value, dict):
            return {key: plain(item) for key, item in value.items()}
        return value
    lines = sorted(json.dumps(plain(row), default=str, sort_keys=True) for row in rows)
    return hashlib.sha256('\n'.join(lines).encode()).hexdigest()


def source_snapshot(admin, client):
    """Solo hashes: no escribe valores de contraseñas, sesiones ni abonados."""
    result = {}
    with admin.cursor() as cur:
        for owner in ['TELECOM_OWNER', 'TELECOM_AUTH_OWNER']:
            cur.execute('SELECT table_name FROM dba_tables WHERE owner=:owner ORDER BY table_name', owner=owner)
            for table, in cur.fetchall():
                if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,29}', table):
                    raise RuntimeError('Tabla inesperada en la instantánea.')
                cur.execute(f'SELECT * FROM {owner}.{table}')
                rows = cur.fetchall()
                result[owner + '.' + table] = {'count': len(rows), 'sha256': digest(rows)}
            cur.execute('SELECT sequence_name,last_number,increment_by,cache_size FROM dba_sequences WHERE sequence_owner=:owner ORDER BY sequence_name', owner=owner)
            result[owner + '.sequences'] = digest(cur.fetchall())
            cur.execute('SELECT grantee,table_name,privilege,grantable FROM dba_tab_privs WHERE owner=:owner ORDER BY grantee,table_name,privilege', owner=owner)
            result[owner + '.grants'] = digest(cur.fetchall())
    db = client['telecom_operaciones']
    for name in sorted(db.list_collection_names()):
        rows = list(db[name].find())
        result['mongo.' + name] = {'count': len(rows), 'sha256': digest(rows)}
    return result


class Sandbox:
    def __init__(self, admin, client, copies):
        self.admin, self.client, self.copies = admin, client, copies
        self.tag = uuid.uuid4().hex[:12]
        self.prefix = 'BD2_T_' + self.tag.upper()
        self.names = {suffix: self.prefix + '_' + suffix for suffix in ['B', 'O', 'R', 'I', 'A']}
        self.dbname = 'telecom_test_' + self.tag
        self.passwords = {suffix: 'T' + secrets.token_hex(24) for suffix in self.names}
        self.created = []
        self.mongo_created = False

    def create(self):
        # All names come from this run's random tag, never a caller-supplied owner.
        with self.admin.cursor() as cur:
            for suffix, name in self.names.items():
                cur.execute('SELECT COUNT(*) FROM dba_users WHERE username=:name', name=name)
                if cur.fetchone()[0]:
                    raise RuntimeError('El destino de pruebas ya existe; no se reutiliza.')
                locked = ' ACCOUNT LOCK' if suffix in ('B', 'I') else ''
                space = 'TELECOM_DATA' if suffix == 'B' else 'USERS'
                cur.execute(f'CREATE USER {name} IDENTIFIED BY "{self.passwords[suffix]}" DEFAULT TABLESPACE {space} QUOTA 80M ON {space}{locked}')
                self.created.append(name)
                if not locked:
                    cur.execute(f'GRANT CREATE SESSION TO {name}')
        self.configure_environment()
        from app.metadata import fields
        from scripts.modelo_telecom import TABLES, INDEXES, COLLECTIONS
        from scripts.preparar_auditoria import DDL as AUDIT_DDL
        from scripts.datos_peru import LOCATIONS
        from tests_support.data import fixture
        from web_api.geography import catalog
        from web_api.identity import DDL as AUTH_DDL

        owner = self.names['B']
        rows, documents = fixture()
        with self.admin.cursor() as cur:
            for name, columns in TABLES.items():
                definition = re.sub(r'REFERENCES ([A-Z_]+)\(', lambda m: f'REFERENCES {owner}.{m[1]}(', ','.join(columns))
                cur.execute(f'CREATE TABLE {owner}.{name} ({definition})')
            for name, (table, columns) in INDEXES.items():
                cur.execute(f'CREATE INDEX {owner}.{name} ON {owner}.{table}({columns})')
            cur.execute(f"CREATE TABLE {owner}.UBIGEO_PERU (ubigeo VARCHAR2(6) PRIMARY KEY CHECK(REGEXP_LIKE(ubigeo,'^[0-9]{{6}}$')),departamento VARCHAR2(100) NOT NULL,provincia VARCHAR2(100) NOT NULL,distrito VARCHAR2(100) NOT NULL)")
            cur.execute(f'CREATE TABLE {owner}.ESTACION_UBIGEO (id_estacion NUMBER(10) PRIMARY KEY REFERENCES {owner}.ESTACION_BASE(id_estacion) ON DELETE CASCADE,ubigeo VARCHAR2(6) NOT NULL REFERENCES {owner}.UBIGEO_PERU(ubigeo))')
            cur.execute(f'CREATE INDEX {owner}.ix_estacion_ubigeo ON {owner}.ESTACION_UBIGEO(ubigeo)')
            cur.execute(AUDIT_DDL.replace('CREATE TABLE AUDITORIA_WEB', f'CREATE TABLE {owner}.AUDITORIA_WEB'))
            for name, columns in [('ix_audit_fecha', 'fecha DESC,id DESC'), ('ix_audit_registro', 'entidad,registro,fecha DESC'), ('ix_audit_operacion', 'operacion')]:
                cur.execute(f'CREATE INDEX {owner}.{name} ON {owner}.AUDITORIA_WEB({columns})')
            for name, records in rows.items():
                columns = list(fields(name))
                cur.executemany(f'INSERT INTO {owner}.{name} ({",".join(columns)}) VALUES ({",".join(":"+str(i+1) for i in range(len(columns)))})', records)
            cur.executemany(f'INSERT INTO {owner}.UBIGEO_PERU VALUES (:ubigeo,:departamento,:provincia,:distrito)', catalog())
            def normalized(value):
                return ''.join(c for c in unicodedata.normalize('NFD', value.casefold()) if unicodedata.category(c) != 'Mn').replace('prov. const. del callao', 'callao')
            lookup = {tuple(normalized(row[key]) for key in ['departamento', 'provincia', 'distrito']): row['ubigeo'] for row in catalog()}
            for row in rows['ESTACION_BASE']:
                district, province, department, *_ = LOCATIONS[(row[0] - 1) % 30]
                code = lookup[tuple(map(normalized, [department, province, district]))]
                cur.execute(f'INSERT INTO {owner}.ESTACION_UBIGEO VALUES (:id,:code)', id=row[0], code=code)
            for table in list(TABLES) + ['UBIGEO_PERU', 'ESTACION_UBIGEO', 'AUDITORIA_WEB']:
                rights = 'SELECT' if table == 'UBIGEO_PERU' else 'SELECT,INSERT' if table == 'AUDITORIA_WEB' else 'SELECT,INSERT,UPDATE,DELETE'
                cur.execute(f'GRANT {rights} ON {owner}.{table} TO {self.names["O"]}')
                cur.execute(f'GRANT SELECT ON {owner}.{table} TO {self.names["R"]}')
            auth = self.names['I']
            for ddl in AUTH_DDL:
                cur.execute(re.sub(r'\bauth_(\w+)', auth + r'.auth_\1', ddl))
            cur.execute(f'INSERT INTO {auth}.auth_mutex VALUES (1)')
            for table, rights in [('users','SELECT,INSERT,UPDATE'),('sessions','SELECT,INSERT,UPDATE,DELETE'),('attempts','SELECT,INSERT,UPDATE,DELETE'),('events','SELECT,INSERT'),('runs','SELECT,INSERT'),('jobs','SELECT,INSERT,UPDATE,DELETE'),('mutex','SELECT,UPDATE')]:
                cur.execute(f'GRANT {rights} ON {auth}.auth_{table} TO {self.names["A"]}')
            self.admin.commit()

        if self.dbname in self.client.list_database_names():
            raise RuntimeError('La base MongoDB de pruebas ya existe.')
        self.mongo_created = True
        db = self.client[self.dbname]
        for name, spec in COLLECTIONS.items():
            db.create_collection(name, validator=spec['validator'], validationLevel='strict', validationAction='error')
            for index in spec['indexes']:
                db[name].create_index(index)
            db[name].insert_many(documents[name])
        # Reuse the deployed audit contract without copying audit records.
        audit_options = self.client['telecom_operaciones'].auditoria_web.options()
        db.create_collection('auditoria_web', **audit_options)
        for index in self.client['telecom_operaciones'].auditoria_web.list_indexes():
            if index['name'] != '_id_':
                db.auditoria_web.create_index(list(index['key'].items()), name=index['name'], unique=index.get('unique', False))
        privileges = [{'resource': {'db': self.dbname, 'collection': name}, 'actions': ['find','insert','update','remove','listIndexes']} for name in COLLECTIONS]
        privileges.extend([
            {'resource': {'db': self.dbname, 'collection': 'auditoria_web'}, 'actions': ['find','insert','listIndexes']},
            {'resource': {'db': self.dbname, 'collection': ''}, 'actions': ['listCollections']},
        ])
        db.command('createRole', 'test_operator', privileges=privileges, roles=[])
        db.command('createUser', 'test_operator', pwd=self.passwords['O'], roles=['test_operator'])
        db.command('createUser', 'test_reader', pwd=self.passwords['R'], roles=['read'])

    def configure_environment(self):
        common = {'oracle_dsn': os.environ['ORACLE_DSN'], 'mongo_host': '127.0.0.1', 'mongo_port': 27018, 'mongo_db': self.dbname, 'mongo_auth_source': self.dbname}
        configs = {role: dict(common, oracle_user=self.names[suffix], oracle_password=self.passwords[suffix], mongo_user='test_' + role, mongo_password=self.passwords[suffix]) for role, suffix in [('operator','O'),('reader','R')]}
        accounts = {name: {'password': 'Prueba-' + secrets.token_hex(18), 'role': role, 'display': name.title()} for name, role in [('operador','operator'),('consulta','reader')]}
        os.environ.update({
            'BD2_TEST_RUN_ID': self.tag, 'BD2_TEST_COPIES': str(self.copies),
            'TELECOM_ORACLE_SCHEMA': self.names['B'], 'TELECOM_AUTH_SCHEMA': self.names['I'],
            'ORACLE_USER': self.names['O'], 'ORACLE_PASSWORD': self.passwords['O'],
            'MONGO_DB': self.dbname, 'MONGO_AUTH_SOURCE': self.dbname,
            'MONGO_USER': 'test_operator', 'MONGO_PASSWORD': self.passwords['O'],
            'BD2_ORACLE_READER_USER': self.names['R'], 'BD2_ORACLE_READER_PASSWORD': self.passwords['R'],
            'BD2_MONGO_READER_USER': 'test_reader', 'BD2_MONGO_READER_PASSWORD': self.passwords['R'],
            'WEB_DB_CONFIG': json.dumps(configs), 'WEB_LOGIN_CONFIG': json.dumps(accounts),
            'WEB_AUTH_CONFIG': json.dumps({'user': self.names['A'], 'password': self.passwords['A'], 'dsn': os.environ['ORACLE_DSN']}),
            'WEB_INTEGRITY_INTERVAL': '0',
        })

    def close(self):
        if not re.fullmatch(r'BD2_T_[A-F0-9]{12}', self.prefix) or self.dbname != 'telecom_test_' + self.tag:
            raise RuntimeError('Limpieza rechazada: nombres de prueba inválidos.')
        errors = []
        if self.mongo_created:
            try:
                db = self.client[self.dbname]
                for name in ['test_operator', 'test_reader']:
                    if db.command('usersInfo', name)['users']:
                        db.command('dropUser', name)
                if db.command('rolesInfo', 'test_operator')['roles']:
                    db.command('dropRole', 'test_operator')
                self.client.drop_database(self.dbname)
            except Exception:
                errors.append('No se pudo limpiar MongoDB ' + self.dbname)
        # Logins first, then owners. Only users successfully created by this object.
        with self.admin.cursor() as cur:
            for suffix in ['A','O','R','I','B']:
                name = self.names[suffix]
                if name not in self.created:
                    continue
                try:
                    cur.execute(f'DROP USER {name} CASCADE')
                except oracledb.Error:
                    errors.append('No se pudo limpiar Oracle ' + name)
        if errors:
            raise RuntimeError('; '.join(errors))


def child_environment():
    env = dict(os.environ)
    for name in ['BD2_ORACLE_ADMIN_PASSWORD', 'BD2_MONGO_ADMIN_PASSWORD', 'BD2_ORACLE_APP_PASSWORD', 'BD2_SECRET_SCAN_VALUES']:
        env.pop(name, None)
    return env


def run_browser(folder):
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', 5173)) == 0:
            raise RuntimeError('El puerto de pruebas 5173 ya está ocupado; no se intervino sobre él.')
    env = dict(child_environment(), BD2_TEST_BASE_URL='http://127.0.0.1:5173', BD2_TEST_EVIDENCE=str(folder))
    with (folder / 'servidor_pruebas.log').open('w', encoding='utf-8') as log:
        server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'web_api.server:create_app', '--factory', '--host', '127.0.0.1', '--port', '5173'], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError('No inició el servidor aislado; consultar su log.')
                try:
                    with urllib.request.urlopen(env['BD2_TEST_BASE_URL'] + '/api/health', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('El servidor de pruebas no respondió.')
            return subprocess.call(['node', 'tests_web/browser_isolated.cjs'], cwd=ROOT, env=env)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--copies', type=int, choices=[1,2], default=1)
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    if os.environ.get('BD2_TEST_RUN_ID'):
        raise RuntimeError('Inicia el ejecutor desde un entorno normal, no desde otro sandbox.')
    folder = ROOT / 'evidencias/pruebas_aisladas' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
    folder.mkdir(parents=True)
    report = {'estado': 'EN_PROCESO', 'registros_por_entidad': args.copies * 30, 'evidencia': str(folder)}
    with oracledb.connect(user='SYS', password=os.environ['BD2_ORACLE_ADMIN_PASSWORD'], dsn=os.environ['ORACLE_DSN'], mode=oracledb.AUTH_MODE_SYSDBA, tcp_connect_timeout=5) as admin, MongoClient('127.0.0.1',27018,username='bd2_admin',password=os.environ['BD2_MONGO_ADMIN_PASSWORD'],authSource='admin',serverSelectionTimeoutMS=5000,tz_aware=True) as client:
        admin.call_timeout = 300000
        before = source_snapshot(admin, client)
        write_json(folder / 'demostracion_antes.json', before)
        sandbox = Sandbox(admin, client, args.copies)
        report.update(oracle=sandbox.names, mongodb=sandbox.dbname)
        write_json(folder / 'resultado.json', report)
        try:
            sandbox.create()
            from tests_support.safety import require_isolated
            require_isolated()
            from web_api.server import WebService
            service = WebService(json.loads(os.environ['WEB_DB_CONFIG'])['operator'])
            try:
                with service.oracle() as conn, conn.cursor() as cur:
                    try:
                        cur.execute('SELECT COUNT(*) FROM TELECOM_OWNER.CLIENTE')
                    except oracledb.DatabaseError as exc:
                        if exc.args[0].code not in (942,1031):
                            raise
                    else:
                        raise RuntimeError('La cuenta de prueba puede leer la demostración.')
                try:
                    service.mongo['telecom_operaciones'].logs_tecnicos.find_one()
                except OperationFailure as exc:
                    if exc.code != 13:
                        raise
                else:
                    raise RuntimeError('La cuenta de prueba puede leer MongoDB de demostración.')
                if set(service.overview().values()) != {30 * args.copies}:
                    raise RuntimeError('La muestra de prueba no coincide con su manifiesto.')
                report['sin_acceso_al_origen'] = True
            finally:
                service.close()
            codes = []
            for name, directory in [('web','tests_web'),('escritorio','tests')]:
                with (folder / (name + '.log')).open('w', encoding='utf-8') as log:
                    code = subprocess.call([sys.executable,'-m','unittest','discover','-s',directory,'-v'], cwd=ROOT, env=child_environment(), stdout=log, stderr=subprocess.STDOUT)
                report[name + '_exit'] = code
                codes.append(code)
                print(f'Pruebas {name}: ' + ('APROBADAS' if code == 0 else 'FALLIDAS') + '; ' + str(folder / (name + '.log')), flush=True)
            if args.browser and not any(codes):
                report['browser_exit'] = run_browser(folder)
                codes.append(report['browser_exit'])
            report['estado'] = 'VERIFICADO' if not any(codes) else 'FALLIDO'
        except Exception as exc:
            report['estado'] = 'FALLIDO'
            detail = str(exc)
            for value in [*sandbox.passwords.values(), os.environ.get('BD2_ORACLE_ADMIN_PASSWORD',''), os.environ.get('BD2_MONGO_ADMIN_PASSWORD','')]:
                if value:
                    detail = detail.replace(value, '[OCULTO]')
            report['error'] = type(exc).__name__ + ': ' + detail[:1500]
            raise
        finally:
            try:
                try:
                    sandbox.close()
                except Exception:
                    report['estado'] = 'FALLIDO'
                    raise
                report['destinos_temporales_eliminados'] = True
            finally:
                after = source_snapshot(admin, client)
                write_json(folder / 'demostracion_despues.json', after)
                report['demostracion_sin_cambios'] = before == after
                if before != after:
                    report['estado'] = 'FALLIDO'
                write_json(folder / 'resultado.json', report)
                print(json.dumps(report, ensure_ascii=False), flush=True)
    return 0 if report['estado'] == 'VERIFICADO' else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Do not serialize configs, connection arguments or passwords on failure.
        print('Validación interrumpida: ' + type(exc).__name__ + '. Consultar la evidencia de esta ejecución.', file=sys.stderr)
        raise SystemExit(1) from None
