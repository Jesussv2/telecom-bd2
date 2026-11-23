"""Integración real: carreras de escritura, rollback del historial y permisos."""
from app.database import BUSINESS_SCHEMA as SCHEMA
import json
import os
import unittest
import uuid
from datetime import datetime, timezone
from bson import ObjectId
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import oracledb
from fastapi.testclient import TestClient
from pymongo.collection import Collection
from pymongo.errors import OperationFailure

from app.metadata import fields
from app.service import Service
from tests_web.test_api import form, ORIGIN
from web_api import changes
from web_api.server import WebService, create_app


from tests_support.safety import require_isolated
from tests_support.data import fixture
from tests_support.lifecycle import prepare_line_removal

class ChangesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        cls.users = json.loads(os.environ['WEB_LOGIN_CONFIG'])
        cls.services = {role: WebService(config, role == 'reader') for role, config in json.loads(os.environ['WEB_DB_CONFIG']).items()}
        cls.app = create_app(cls.users, cls.services)

    @classmethod
    def tearDownClass(cls):
        for service in cls.services.values():
            service.close()

    def setUp(self):
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.svc = self.services['operator']
        self.before = self.svc.overview()
        self.created = []
        self.login(self.client)

    def tearDown(self):
        try:
            for name, key in reversed(self.created):
                if name == 'LINEA':
                    prepare_line_removal(self.svc, key)
                row = self.svc.get(name, key)
                if row:
                    self.svc.delete(name, key, changes.version(row), actor='prueba:limpieza')
            self.assertEqual(self.svc.overview(), self.before)
        finally:
            self.client.close()

    def login(self, client, username='operador'):
        response = client.post('/api/auth/login', headers=ORIGIN, json={'username': username, 'password': self.users[username]['password']})
        self.assertEqual(response.status_code, 200, response.text)
        return {**ORIGIN, 'X-CSRF-Token': response.json()['csrf']}

    def headers(self, row=None):
        result = {**ORIGIN, 'X-CSRF-Token': self.client.get('/api/auth/me').json()['csrf']}
        if row:
            result['If-Match'] = '"' + row['_version'] + '"'
        return result

    def values(self, name):
        tables, docs = fixture()
        if name == 'CLIENTE':
            values = form(name, dict(zip(fields(name), tables[name][0])))
            suffix = uuid.uuid4().int % 10000000
            values.update(numero_documento=str(80000000 + suffix), telefono_contacto=f'+5195{suffix:07d}', nombre='Prueba auditoría ' + uuid.uuid4().hex[:8])
        else:
            values = form(name, docs[name][0])
            values['mensaje'] = 'Prueba auditoría ' + uuid.uuid4().hex
        return values

    def create(self, name):
        values = self.values(name)
        response = self.client.post('/api/entities/' + name, headers=self.headers(), json={'values': values})
        self.assertEqual(response.status_code, 201, response.text)
        key = response.json()['id']
        self.created.append((name, key))
        return key, self.read(name, key)

    def read(self, name, key):
        response = self.client.get(f'/api/entities/{name}/{key}')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers['etag'], '"' + response.json()['_version'] + '"')
        return response.json()

    def history(self, name, key):
        response = self.client.get('/api/audit', params={'entity': name, 'record': str(key)})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_versions_required_for_update_and_delete(self):
        for name in ['CLIENTE', 'logs_tecnicos']:
            key, row = self.create(name)
            url = f'/api/entities/{name}/{key}'
            for method in ['PUT', 'DELETE']:
                response = self.client.request(method, url, headers=self.headers(), json={'values': form(name, row)} if method == 'PUT' else None)
                self.assertEqual(response.status_code, 428, response.text)
            response = self.client.put(url, headers={**self.headers(), 'If-Match': '*'}, json={'values': form(name, row)})
            self.assertEqual(response.status_code, 422, response.text)
            self.assertEqual(self.read(name, key), row)
            self.assertEqual(self.history(name, key)['total'], 1)

    def test_stale_edit_and_delete_cannot_overwrite(self):
        for name, field in [('CLIENTE', 'nombre'), ('logs_tecnicos', 'mensaje')]:
            key, old = self.create(name)
            values = form(name, old)
            values[field] = 'Cambio ganador'
            url = f'/api/entities/{name}/{key}'
            response = self.client.put(url, headers=self.headers(old), json={'values': values})
            self.assertEqual(response.status_code, 200, response.text)
            values[field] = 'Cambio obsoleto'
            response = self.client.put(url, headers=self.headers(old), json={'values': values})
            self.assertEqual(response.status_code, 409, response.text)
            self.assertEqual(response.json()['code'], 'version_conflict')
            self.assertEqual(self.client.delete(url, headers=self.headers(old)).status_code, 409)
            current = self.read(name, key)
            self.assertEqual(current[field], 'Cambio ganador')
            self.assertEqual(self.history(name, key)['total'], 2)
            self.assertEqual(self.client.delete(url, headers=self.headers(current)).status_code, 200)
            self.assertEqual(self.client.get(url).status_code, 404)
            # Se conserva el historial incluso después de eliminar el registro.
            history = self.history(name, key)
            self.assertEqual(history['total'], 3)
            self.assertEqual(history['rows'][0]['accion'], 'ELIMINAR')
            self.assertEqual(self.client.put(url, headers=self.headers(current), json={'values': values}).status_code, 409)

    def test_parallel_edit_has_exactly_one_winner(self):
        for name, field in [('CLIENTE', 'nombre'), ('logs_tecnicos', 'mensaje')]:
            key, row = self.create(name)
            clients = [TestClient(self.app, raise_server_exceptions=False) for _ in range(2)]
            headers = [dict(self.login(client), **{'If-Match': row['_version']}) for client in clients]
            def write(index):
                values = form(name, row)
                values[field] = 'Concurrente ' + str(index)
                return clients[index].put(f'/api/entities/{name}/{key}', headers=headers[index], json={'values': values})
            try:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    responses = list(pool.map(write, [0, 1]))
                self.assertEqual(sorted(r.status_code for r in responses), [200, 409], [r.text for r in responses])
                self.assertEqual(self.history(name, key)['total'], 2)
            finally:
                for client in clients:
                    client.close()

    def test_external_writes_invalidate_web_version(self):
        for name, field in [('CLIENTE', 'nombre'), ('logs_tecnicos', 'mensaje')]:
            key, old = self.create(name)
            values = form(name, old)
            values[field] = 'Cambio externo'
            # Simula una escritura externa sobre el entorno aislado de esta prueba.
            Service.save(self.svc, name, values, key)
            response = self.client.put(f'/api/entities/{name}/{key}', headers=self.headers(old), json={'values': form(name, old)})
            self.assertEqual(response.status_code, 409, response.text)
            self.assertEqual(self.read(name, key)[field], values[field])

    def test_audit_failure_rolls_back_oracle_create_update_delete(self):
        key, row = self.create('CLIENTE')
        values = form('CLIENTE', row)
        values['nombre'] = 'No debe persistir'
        before = self.svc.overview()
        with patch('web_api.changes.oracle_audit', side_effect=RuntimeError('Fallo simulado')):
            for method, url, body in [('POST', '/api/entities/CLIENTE', {'values': self.values('CLIENTE')}),
                                      ('PUT', f'/api/entities/CLIENTE/{key}', {'values': values}),
                                      ('DELETE', f'/api/entities/CLIENTE/{key}', None)]:
                response = self.client.request(method, url, headers=self.headers(row), json=body)
                self.assertEqual(response.status_code, 503, response.text)
                self.assertEqual(self.svc.overview(), before)
                self.assertEqual(self.read('CLIENTE', key), row)
        self.assertEqual(self.history('CLIENTE', key)['total'], 1)

    def test_audit_failure_rolls_back_mongo_create_update_delete(self):
        key, row = self.create('logs_tecnicos')
        values = form('logs_tecnicos', row)
        values['mensaje'] = 'No debe persistir'
        original = Collection.insert_one
        def failing(collection, *args, **kwargs):
            if collection.name == 'auditoria_web':
                raise RuntimeError('Fallo simulado de auditoría')
            return original(collection, *args, **kwargs)
        before = self.svc.overview()
        with patch.object(Collection, 'insert_one', failing):
            for method, url, body in [('POST', '/api/entities/logs_tecnicos', {'values': self.values('logs_tecnicos')}),
                                      ('PUT', f'/api/entities/logs_tecnicos/{key}', {'values': values}),
                                      ('DELETE', f'/api/entities/logs_tecnicos/{key}', None)]:
                response = self.client.request(method, url, headers=self.headers(row), json=body)
                self.assertEqual(response.status_code, 503, response.text)
                self.assertEqual(self.svc.overview(), before)
                self.assertEqual(self.read('logs_tecnicos', key), row)
        self.assertEqual(self.history('logs_tecnicos', key)['total'], 1)

    def test_history_is_persistent_readable_and_append_only(self):
        for name, engine in [('CLIENTE', 'Oracle'), ('logs_tecnicos', 'MongoDB')]:
            key, row = self.create(name)
            history = self.history(name, key)
            item = history['rows'][0]
            self.assertEqual(item['usuario'], 'operador')
            self.assertEqual(item['motor'], engine)
            other_app = create_app(self.users, self.services)
            with TestClient(other_app, raise_server_exceptions=False) as fresh:
                self.login(fresh, 'consulta')
                response = fresh.get(f"/api/audit/{engine}/{item['id']}")
                self.assertEqual(response.status_code, 200, response.text)
                detail = response.json()
                self.assertIsNone(detail['antes'])
                self.assertEqual(detail['despues'][next(iter(fields(name))) if name == 'CLIENTE' else '_id'], row[next(iter(fields(name))) if name == 'CLIENTE' else '_id'])
                self.assertEqual(detail['version_despues'], row['_version'])
        for role in ['operator', 'reader']:
            svc = self.services[role]
            with svc.oracle() as conn, conn.cursor() as cur:
                for sql in [f'UPDATE {SCHEMA}.AUDITORIA_WEB SET usuario=usuario WHERE 1=0', f'DELETE FROM {SCHEMA}.AUDITORIA_WEB WHERE 1=0']:
                    with self.assertRaises(oracledb.Error):
                        cur.execute(sql)
            for action in [lambda: svc.db.auditoria_web.update_one({'_id': 'inexistente'}, {'$set': {'usuario': 'x'}}),
                           lambda: svc.db.auditoria_web.delete_one({'_id': 'inexistente'})]:
                with self.assertRaises(OperationFailure) as ctx:
                    action()
                self.assertEqual(ctx.exception.code, 13)
        with TestClient(self.app) as anonymous:
            self.assertEqual(anonymous.get('/api/audit').status_code, 401)
            self.assertEqual(anonymous.get('/api/audit/Oracle/inexistente').status_code, 401)

    def test_nested_version_named_business_field_is_preserved(self):
        values = self.values('logs_tecnicos')
        values['contexto'] = {'_version': 'dato de negocio', 'nested': {'_version': 'otro dato'}}
        response = self.client.post('/api/entities/logs_tecnicos', headers=self.headers(), json={'values': values})
        self.assertEqual(response.status_code, 201, response.text)
        key = response.json()['id']; self.created.append(('logs_tecnicos', key))
        item = self.history('logs_tecnicos', key)['rows'][0]
        detail = self.client.get('/api/audit/MongoDB/' + item['id']).json()
        self.assertEqual(detail['despues']['contexto'], values['contexto'])

    def test_contract_and_line_share_audit_transaction_and_operation(self):
        tables, _ = fixture()
        contract = form('CONTRATO', dict(zip(fields('CONTRATO'), tables['CONTRATO'][0])))
        line = form('LINEA', dict(zip(fields('LINEA'), tables['LINEA'][0])))
        contract['codigo'] = 'AU-' + uuid.uuid4().hex[:12]
        line.update(numero=str(920000000 + uuid.uuid4().int % 10000000), iccid=f'8951{uuid.uuid4().int % 10**16:016d}')
        response = self.client.post('/api/contracts', headers=self.headers(), json={'contract': contract, 'line': line})
        self.assertEqual(response.status_code, 201, response.text)
        cid, lid = response.json()['id'], response.json()['line_id']
        self.created.extend([('CONTRATO', cid), ('LINEA', lid)])
        first = self.history('CONTRATO', cid)['rows'][0]
        second = self.history('LINEA', lid)['rows'][0]
        self.assertEqual(first['operacion'], second['operacion'])
        original = changes.oracle_audit
        calls = []
        def fail_second(cur, item):
            calls.append(item)
            if len(calls) == 2:
                raise RuntimeError('Fallo simulado en segundo evento')
            return original(cur, item)
        contract['codigo'] += 'R'
        line.update(numero=str(int(line['numero']) + 1), iccid=str(int(line['iccid']) + 1))
        before = self.svc.overview()
        with patch('web_api.changes.oracle_audit', fail_second):
            response = self.client.post('/api/contracts', headers=self.headers(), json={'contract': contract, 'line': line})
        self.assertEqual(response.status_code, 503, response.text)
        self.assertEqual(self.svc.overview(), before)
        with self.svc.oracle() as conn, conn.cursor() as cur:
            cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.AUDITORIA_WEB WHERE operacion=:op', op=calls[0]['operacion'])
            self.assertEqual(cur.fetchone()[0], 0)

    def test_station_location_participates_in_version_and_audit(self):
        tables, _ = fixture()
        values = form('ESTACION_BASE', dict(zip(fields('ESTACION_BASE'), tables['ESTACION_BASE'][0])))
        suffix = uuid.uuid4().hex[:10]
        values['codigo'] = 'AU-' + suffix
        values['nombre'] = 'Estación auditoría ' + suffix
        response = self.client.post('/api/entities/ESTACION_BASE', headers=self.headers(), json={'values': values})
        self.assertEqual(response.status_code, 201, response.text)
        key = response.json()['id']; self.created.append(('ESTACION_BASE', key))
        old = self.read('ESTACION_BASE', key)
        values.update(departamento='04', provincia='0401', ubigeo='040101')
        response = self.client.put('/api/entities/ESTACION_BASE/' + str(key), headers=self.headers(old), json={'values': values})
        self.assertEqual(response.status_code, 200, response.text)
        current = self.read('ESTACION_BASE', key)
        self.assertNotEqual(current['_version'], old['_version'])
        self.assertEqual(current['distrito'], 'Arequipa')
        self.assertEqual(self.client.delete('/api/entities/ESTACION_BASE/' + str(key), headers=self.headers(old)).status_code, 409)
        item = self.history('ESTACION_BASE', key)['rows'][0]
        detail = self.client.get('/api/audit/Oracle/' + item['id']).json()
        self.assertEqual(detail['antes']['ubigeo'], '150122')
        self.assertEqual(detail['despues']['ubigeo'], '040101')

    def test_history_filters_and_pagination(self):
        key, _ = self.create('CLIENTE')
        response = self.client.get('/api/audit', params={'entity': 'CLIENTE', 'record': str(key), 'action': 'CREAR', 'user': 'operador', 'page': 2})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['page'], 1)
        self.assertEqual(response.json()['total'], 1)
        response = self.client.get('/api/audit', params={'entity': 'CLIENTE', 'record': str(key), 'action': 'ELIMINAR'})
        self.assertEqual(response.json()['total'], 0)
        for params in [{'entity': 'INVENTADO'}, {'action': 'INVENTADO'}, {'page': 0}]:
            self.assertIn(self.client.get('/api/audit', params=params).status_code, [400, 422])

    def test_mongo_audit_uses_stored_bson_timestamp_precision(self):
        values = self.values('logs_tecnicos')
        values['fecha'] = '2026-11-04T05:00:00.123456Z'
        response = self.client.post('/api/entities/logs_tecnicos', headers=self.headers(), json={'values': values})
        self.assertEqual(response.status_code, 201, response.text)
        key = response.json()['id']; self.created.append(('logs_tecnicos', key))
        row = self.read('logs_tecnicos', key)
        item = self.history('logs_tecnicos', key)['rows'][0]
        detail = self.client.get('/api/audit/MongoDB/' + item['id']).json()
        self.assertEqual(detail['despues']['fecha'], row['fecha'])
        self.assertEqual(detail['version_despues'], row['_version'])

    def test_versions_preserve_nested_types_and_ignore_object_key_order(self):
        oid = ObjectId()
        now = datetime.now(timezone.utc)
        for native, text in [(oid, str(oid)), (now, now.isoformat()), (1, '1'), (True, 1)]:
            self.assertNotEqual(changes.version({'contexto': {'value': native}}), changes.version({'contexto': {'value': text}}))
        self.assertEqual(changes.version({'b': {'y': 2, 'x': 1}, 'a': 1}), changes.version({'a': 1, 'b': {'x': 1, 'y': 2}}))
