"""Preparación local idempotente; secretos exclusivamente en el entorno del proceso."""
import argparse
import hashlib
import json
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from app.runtime import runtime_root

import oracledb
from bson import json_util
from pymongo import MongoClient
from pymongo.errors import AutoReconnect, OperationFailure

from scripts.modelo_telecom import TABLES, COLLECTIONS
from web_api.changes import serial

ROOT = Path(__file__).resolve().parents[1]
DDL = '''CREATE TABLE AUDITORIA_WEB (
 id VARCHAR2(36) PRIMARY KEY,
 fecha TIMESTAMP(6) WITH TIME ZONE NOT NULL,
 usuario VARCHAR2(100) NOT NULL,
 entidad VARCHAR2(40) NOT NULL,
 registro VARCHAR2(80) NOT NULL,
 accion VARCHAR2(10) NOT NULL CHECK(accion IN ('CREAR','EDITAR','ELIMINAR')),
 operacion VARCHAR2(36) NOT NULL,
 antes CLOB CHECK(antes IS JSON),
 despues CLOB CHECK(despues IS JSON),
 version_antes VARCHAR2(64),
 version_despues VARCHAR2(64)
)'''


def mongo():
    return MongoClient('127.0.0.1', 27018, username='bd2_admin',
                       password=os.environ['BD2_MONGO_ADMIN_PASSWORD'], authSource='admin',
                       directConnection=True, serverSelectionTimeoutMS=3000, tz_aware=True)


def oracle():
    return oracledb.connect(user=os.environ['ORACLE_USER'], password=os.environ['ORACLE_PASSWORD'], dsn=os.environ['ORACLE_DSN'])


def snapshot():
    folder = ROOT / 'exportaciones' / ('antes_auditoria_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    with oracle() as conn, conn.cursor() as cur, mongo() as client:
        counts = {}
        for name in list(TABLES) + ['UBIGEO_PERU', 'ESTACION_UBIGEO']:
            cur.execute('SELECT * FROM ' + name)
            cols = [c[0].lower() for c in cur.description]
            rows = [serial(dict(zip(cols, row))) for row in cur]
            (folder / (name + '.json')).write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
            counts[name] = len(rows)
        for name in COLLECTIONS:
            rows = list(client[os.environ['MONGO_DB']][name].find())
            (folder / (name + '.json')).write_text(json_util.dumps(rows, ensure_ascii=False), encoding='utf-8')
            counts[name] = len(rows)
    hashes = {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in folder.glob('*.json')}
    (folder / 'manifest.json').write_text(json.dumps({'counts': counts, 'sha256': hashes}, indent=2), encoding='utf-8')
    print('Respaldo previo: ' + str(folder))


def configure():
    runtime = runtime_root()
    path = runtime / 'config/mongod.cfg'
    text = path.read_text(encoding='utf-8-sig')
    if 'replSetName:' in text:
        if 'replSetName: bd2rs' not in text and 'replSetName: "bd2rs"' not in text:
            raise RuntimeError('Replica set existente desconocido; no se modificó la configuración.')
        print('Replica set del proyecto ya configurado.')
        return
    if 'keyFile:' in text or text.count('security:') != 1:
        raise RuntimeError('Configuración de autenticación inesperada; no se modificó.')
    backup = path.with_name('mongod.antes-auditoria.cfg')
    if not backup.exists():
        backup.write_text(text, encoding='utf-8')
    key = runtime / 'config/mongodb-replica.key'
    if not key.exists():
        key.write_text(secrets.token_urlsafe(512).replace('-', 'A').replace('_', 'B'), encoding='ascii')
    text = text.replace('security:', "security:\n  keyFile: '" + key.as_posix() + "'")
    text += '\nreplication:\n  replSetName: bd2rs\n'
    path.write_text(text, encoding='utf-8')
    print('Configuración local preparada; requiere reiniciar solo MongoDB 27018.')


def shutdown():
    with mongo() as client:
        hello = client.admin.command('hello')
        if hello.get('setName') == 'bd2rs':
            print('Replica set ya activo; no se reinició.')
            return
        try:
            client.admin.command({'shutdown': 1, 'timeoutSecs': 10})
        except AutoReconnect:
            pass
    print('Instancia 27018 detenida de forma controlada.')


def apply():
    with mongo() as client:
        try:
            client.admin.command('replSetGetStatus')
        except OperationFailure as exc:
            if exc.code != 94:
                raise
            client.admin.command({'replSetInitiate': {'_id': 'bd2rs', 'members': [{'_id': 0, 'host': 'localhost:27018'}]}})
        for _ in range(60):
            if client.admin.command('hello').get('isWritablePrimary'):
                break
            time.sleep(.5)
        else:
            raise RuntimeError('El nodo no se convirtió en PRIMARY.')
        db = client[os.environ['MONGO_DB']]
        if 'auditoria_web' not in db.list_collection_names():
            db.create_collection('auditoria_web', validator={'$jsonSchema': {'bsonType': 'object',
                'required': ['_id', 'id', 'fecha', 'usuario', 'entidad', 'registro', 'accion', 'operacion', 'antes', 'despues'],
                'properties': {'_id': {'bsonType': 'string'}, 'fecha': {'bsonType': 'date'},
                               'accion': {'enum': ['CREAR', 'EDITAR', 'ELIMINAR']}}}})
        db.auditoria_web.create_index([('fecha', -1), ('id', -1)], name='ix_audit_fecha')
        db.auditoria_web.create_index([('entidad', 1), ('registro', 1), ('fecha', -1)], name='ix_audit_registro')
        db.auditoria_web.create_index('operacion', name='ix_audit_operacion')
        db.auditoria_web.create_index([('usuario', 1), ('fecha', -1)], name='ix_audit_usuario')
        for role, user, actions in [('telecom_web_operador', 'telecom_app', ['find', 'insert', 'update', 'remove']),
                                    ('telecom_web_lector', 'telecom_lector', ['find'])]:
            privileges = [{'resource': {'db': db.name, 'collection': name}, 'actions': actions} for name in COLLECTIONS]
            privileges += [{'resource': {'db': db.name, 'collection': 'auditoria_web'},
                            'actions': ['find', 'insert'] if user == 'telecom_app' else ['find']}]
            exists = db.command('rolesInfo', role)['roles']
            db.command({'updateRole' if exists else 'createRole': role, 'privileges': privileges, 'roles': []})
            # Sustituye permisos amplios por la misma capacidad sobre las seis colecciones de negocio.
            db.command('updateUser', user, roles=[{'role': role, 'db': db.name}])
    with oracle() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM user_tables WHERE table_name='AUDITORIA_WEB'")
        if not cur.fetchone()[0]:
            cur.execute(DDL)
        cur.execute('SELECT index_name FROM user_indexes')
        indices = {r[0] for r in cur}
        for name, columns in [('IX_AUDIT_FECHA', 'fecha DESC,id DESC'), ('IX_AUDIT_REGISTRO', 'entidad,registro,fecha DESC'), ('IX_AUDIT_OPERACION', 'operacion'), ('IX_AUDIT_USUARIO', 'usuario,fecha DESC')]:
            if name not in indices:
                cur.execute('CREATE INDEX ' + name + ' ON AUDITORIA_WEB(' + columns + ')')
        cur.execute('GRANT SELECT,INSERT ON AUDITORIA_WEB TO TELECOM_APP')
        cur.execute('GRANT SELECT ON AUDITORIA_WEB TO TELECOM_LECTOR')
    indices = '\nCREATE INDEX ix_audit_fecha ON AUDITORIA_WEB(fecha DESC,id DESC);\nCREATE INDEX ix_audit_registro ON AUDITORIA_WEB(entidad,registro,fecha DESC);\nCREATE INDEX ix_audit_operacion ON AUDITORIA_WEB(operacion);\nCREATE INDEX ix_audit_usuario ON AUDITORIA_WEB(usuario,fecha DESC);\n'
    (ROOT / 'oracle/08_auditoria.sql').write_text('-- Ejecutar como TELECOM_OWNER si la tabla no existe.\n' + DDL + ';' + indices + 'GRANT SELECT,INSERT ON AUDITORIA_WEB TO TELECOM_APP;\nGRANT SELECT ON AUDITORIA_WEB TO TELECOM_LECTOR;\n', encoding='utf-8')
    print('Auditoría persistente creada. Permisos de operación: agregar y consultar; sin editar ni eliminar historial.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('step', choices=['snapshot', 'configure', 'shutdown', 'apply'])
    globals()[parser.parse_args().step]()
