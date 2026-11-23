"""Regresiones H01/H02 sobre documentos reales y transacciones comerciales."""
import copy
import json
import os
import threading
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from bson import ObjectId
from fastapi.testclient import TestClient
from app.database import BUSINESS_SCHEMA as SCHEMA
from app.metadata import fields
from app.service import BusinessError, Service
from app.numbers import decimal_value
from tests_support.data import fixture
from tests_support.lifecycle import prepare_line_removal
from tests_support.safety import require_isolated
from tests_web.test_api import form, ORIGIN
from web_api import changes, integrity
from web_api.server import WebService, create_app


class DataIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        cls.svc = WebService(json.loads(os.environ['WEB_DB_CONFIG'])['operator'])

    @classmethod
    def tearDownClass(cls):
        cls.svc.close()

    def setUp(self):
        self.created = []
        self.baseline = self.svc.overview()

    def tearDown(self):
        ordered = list(reversed([item for item in self.created if item[0] != 'CONTRATO']))
        ordered.extend(reversed([item for item in self.created if item[0] == 'CONTRATO']))
        for name, key in ordered:
            row = self.svc.get(name, str(key))
            if row:
                if name == 'LINEA':
                    prepare_line_removal(self.svc, key)
                    row = self.svc.get(name, str(key))
                self.svc.delete(name, str(key), changes.version(row), 'prueba:limpieza')
        self.assertEqual(self.svc.overview(), self.baseline)

    def document(self, name, **extras):
        _, docs = fixture()
        doc = copy.deepcopy(docs[name][0])
        doc.update(_id=ObjectId(), **extras)
        self.svc.db[name].insert_one(doc)
        self.created.append((name, doc['_id']))
        return doc['_id']

    def contract(self, state='SUSPENDIDO'):
        rows, _ = fixture()
        values = form('CONTRATO', dict(zip(fields('CONTRATO'), rows['CONTRATO'][0])))
        values.update(codigo='RG-' + uuid.uuid4().hex[:12], estado=state)
        key = self.svc.save('CONTRATO', values, actor='prueba:regresion')
        self.created.append(('CONTRATO', key))
        return key

    def pair(self, state='ACTIVO'):
        rows, _ = fixture()
        c = form('CONTRATO', dict(zip(fields('CONTRATO'), rows['CONTRATO'][0])))
        c.update(codigo='RG-' + uuid.uuid4().hex[:12], estado=state)
        line = form('LINEA', dict(zip(fields('LINEA'), rows['LINEA'][0])))
        line.update(numero=str(930000000 + uuid.uuid4().int % 10000000), iccid=f'8951{uuid.uuid4().int % 10**16:016d}', estado='ACTIVA' if state == 'ACTIVO' else 'SUSPENDIDA')
        cid, lid = self.svc.new_contract(c, line, actor='prueba:regresion')
        self.created.extend([('CONTRATO', cid), ('LINEA', lid)])
        return cid, lid

    def update(self, name, key, writer='web', **values):
        before = self.svc.get(name, str(key))
        payload = dict(form(name, before), **values)
        if writer == 'servicio':
            return Service.save(self.svc, name, payload, key)
        return self.svc.save(name, payload, key, changes.version(before), 'prueba:regresion')

    def assert_consistent(self):
        with self.svc.oracle() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.CONTRATO c WHERE c.estado='ACTIVO' AND NOT EXISTS (SELECT 1 FROM {SCHEMA}.LINEA l WHERE l.id_contrato=c.id_contrato)")
            self.assertEqual(cur.fetchone()[0], 0)
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO c ON c.id_contrato=l.id_contrato WHERE l.estado='ACTIVA' AND c.estado<>'ACTIVO'")
            self.assertEqual(cur.fetchone()[0], 0)

    def test_edit_preserves_unknown_root_and_structured_fields_and_audits_them(self):
        for writer in ['web', 'servicio']:
            with self.subTest(writer=writer):
                key = self.document('mediciones_senal', external_metadata={'sensor':'RG','nested':[1,2]})
                self.svc.db.mediciones_senal.update_one({'_id':key}, {'$set':{'metricas.calibracion':{'fuente':'laboratorio'}}})
                self.update('mediciones_senal', key, writer, **{'metricas.sinr_db':19.5})
                after = self.svc.db.mediciones_senal.find_one({'_id':key})
                self.assertEqual(after['external_metadata'], {'sensor':'RG','nested':[1,2]})
                self.assertEqual(after['metricas']['calibracion'], {'fuente':'laboratorio'})
                self.assertEqual(decimal_value(after['metricas']['sinr_db']), 19.5)
                if writer == 'web':
                    audit = self.svc.db.auditoria_web.find_one({'entidad':'mediciones_senal','registro':str(key)})
                    self.assertEqual(audit['antes']['external_metadata'], audit['despues']['external_metadata'])

    def test_reference_repair_preserves_root_nested_and_array_metadata(self):
        key = self.document('reportes_incidencia', id_solicitud=987654321, extra={'importado':True})
        self.svc.db.reportes_incidencia.update_one({'_id':key}, {'$set':{'recursos.origen':'inventario','acciones.0.extra':{'ticket':'RG'}}})
        before = self.svc.get('reportes_incidencia', str(key))
        result = integrity.repair(self.svc, 'reportes_incidencia', str(key), {'id_solicitud':1}, changes.version(before), 'prueba:regresion', 'Reasignación de referencia temporal')
        after = self.svc.db.reportes_incidencia.find_one({'_id':key})
        self.assertEqual(after['id_solicitud'], 1)
        self.assertEqual(after['extra'], {'importado':True})
        self.assertEqual(after['recursos']['origen'], 'inventario')
        self.assertEqual(after['acciones'][0]['extra'], {'ticket':'RG'})
        audit = self.svc.db.auditoria_web.find_one({'operacion':result['operation']})
        self.assertEqual(audit['despues']['extra'], after['extra'])

    def test_optional_removal_and_array_replacement_are_intentional(self):
        key = self.document('registros_conexion')
        self.update('registros_conexion', key, fin='')
        self.assertNotIn('fin', self.svc.db.registros_conexion.find_one({'_id':key}))
        key = self.document('reportes_incidencia')
        self.svc.db.reportes_incidencia.update_one({'_id':key}, {'$set':{'acciones.0.extra':'no copiar por posición'}})
        self.update('reportes_incidencia', key, acciones=[])
        self.assertEqual(self.svc.db.reportes_incidencia.find_one({'_id':key})['acciones'], [])
        key = self.document('logs_tecnicos', contexto={'uno':1,'dos':2}, extra='conservar')
        self.update('logs_tecnicos', key, contexto={'uno':3})
        after = self.svc.db.logs_tecnicos.find_one({'_id':key})
        self.assertEqual(after['contexto'], {'uno':3})
        self.assertEqual(after['extra'], 'conservar')

    def test_reference_repair_preserves_optional_group_with_only_unknown_fields(self):
        key = self.document('reportes_incidencia', id_solicitud=987654321, recursos={'origen':{'sistema':'importación'}})
        before = self.svc.get('reportes_incidencia', str(key))
        integrity.repair(self.svc, 'reportes_incidencia', str(key), {'id_solicitud':1}, changes.version(before), 'prueba:regresion', 'Reparación temporal sin reconstruir metadatos')
        after = self.svc.db.reportes_incidencia.find_one({'_id':key})
        self.assertEqual(after['recursos'], {'origen':{'sistema':'importación'}})
        self.assertEqual(after['id_solicitud'], 1)

    def test_form_edit_preserves_optional_group_with_only_unknown_fields(self):
        for writer in ['web','servicio']:
            with self.subTest(writer=writer):
                key = self.document('reportes_incidencia', recursos={'origen':{'sistema':'importación'}})
                self.update('reportes_incidencia', key, writer, diagnostico='Diagnóstico actualizado')
                after = self.svc.db.reportes_incidencia.find_one({'_id':key})
                self.assertEqual(after['recursos'], {'origen':{'sistema':'importación'}})

    def test_failed_audit_rolls_back_preserved_document(self):
        key = self.document('mediciones_senal', extra={'conservar':True})
        before = self.svc.db.mediciones_senal.find_one({'_id':key})
        from pymongo.collection import Collection
        original = Collection.insert_one
        def fail_audit(collection, *args, **kwargs):
            if collection.name == 'auditoria_web':
                raise RuntimeError('Fallo de auditoría simulado')
            return original(collection, *args, **kwargs)
        with patch.object(Collection, 'insert_one', fail_audit):
            with self.assertRaises(RuntimeError):
                self.update('mediciones_senal', key, **{'metricas.sinr_db':11})
        self.assertEqual(self.svc.db.mediciones_senal.find_one({'_id':key}), before)

    def test_contract_state_changes_reject_active_lines_in_both_interfaces(self):
        for writer in ['web','servicio']:
            for state in ['SUSPENDIDO','CANCELADO']:
                with self.subTest(writer=writer, state=state):
                    cid, lid = self.pair()
                    with self.assertRaises(BusinessError):
                        self.update('CONTRATO', cid, writer, estado=state)
                    self.assertEqual(self.svc.get('CONTRATO', str(cid))['estado'], 'ACTIVO')
                    self.assertEqual(self.svc.get('LINEA', str(lid))['estado'], 'ACTIVA')
        self.assert_consistent()

    def test_active_contract_cannot_lose_or_reassign_its_only_line(self):
        for writer in ['web','servicio']:
            with self.subTest(writer=writer):
                cid, lid = self.pair()
                target = self.contract()
                with self.assertRaises(BusinessError):
                    if writer == 'servicio':
                        Service.delete(self.svc, 'LINEA', lid)
                    else:
                        self.svc.delete('LINEA', str(lid), changes.version(self.svc.get('LINEA', str(lid))))
                with self.assertRaises(BusinessError):
                    self.update('LINEA', lid, writer, id_contrato=target, estado='SUSPENDIDA')
                self.assertEqual(self.svc.get('LINEA', str(lid))['id_contrato'], cid)
        self.assert_consistent()

    def test_inactive_contract_rejects_line_activation_including_joint_creation(self):
        for writer in ['web','servicio']:
            with self.subTest(writer=writer):
                cid, lid = self.pair('SUSPENDIDO')
                with self.assertRaises(BusinessError):
                    self.update('LINEA', lid, writer, estado='ACTIVA')
                rows,_ = fixture()
                c = form('CONTRATO', dict(zip(fields('CONTRATO'), rows['CONTRATO'][0])))
                c.update(codigo='RG-' + uuid.uuid4().hex[:12], estado='CANCELADO')
                line = form('LINEA', dict(zip(fields('LINEA'), rows['LINEA'][0])))
                line.update(numero=str(940000000 + uuid.uuid4().int % 10000000), iccid=f'8951{uuid.uuid4().int % 10**16:016d}')
                before = self.svc.overview()
                try:
                    result = Service.new_contract(self.svc, c, line) if writer == 'servicio' else self.svc.new_contract(c, line)
                except BusinessError:
                    pass
                else:
                    self.created.extend([('CONTRATO',result[0]),('LINEA',result[1])])
                    self.fail('El alta conjunta permitió una línea activa bajo un contrato cancelado.')
                self.assertEqual(self.svc.overview(), before)
        self.assert_consistent()

    def test_valid_transitions_reassignment_and_delete_are_supported(self):
        for writer in ['web','servicio']:
            with self.subTest(writer=writer):
                cid, lid = self.pair()
                self.update('LINEA', lid, writer, estado='SUSPENDIDA')
                self.update('CONTRATO', cid, writer, estado='SUSPENDIDO')
                target = self.contract()
                self.update('LINEA', lid, writer, id_contrato=target)
                self.update('CONTRATO', target, writer, estado='ACTIVO')
                self.update('LINEA', lid, writer, estado='ACTIVA')
                self.update('LINEA', lid, writer, estado='BAJA')
                self.update('CONTRATO', target, writer, estado='CANCELADO')
                self.svc.delete('LINEA', str(lid), changes.version(self.svc.get('LINEA', str(lid))))
                with self.assertRaises(BusinessError):
                    self.update('CONTRATO', target, writer, estado='ACTIVO')
        self.assert_consistent()

    def test_standalone_line_creation_requires_an_active_parent_for_active_state(self):
        for writer in ['web','servicio']:
            with self.subTest(writer=writer):
                cid = self.contract()
                rows,_ = fixture()
                values = form('LINEA', dict(zip(fields('LINEA'), rows['LINEA'][0])))
                values.update(id_contrato=cid, numero=str(950000000 + uuid.uuid4().int % 10000000), iccid=f'8951{uuid.uuid4().int % 10**16:016d}')
                try:
                    key = Service.save(self.svc, 'LINEA', values) if writer == 'servicio' else self.svc.save('LINEA', values)
                except BusinessError:
                    pass
                else:
                    self.created.append(('LINEA', key))
                    self.fail('El alta individual permitió una línea activa con contrato suspendido.')
        self.assert_consistent()

    def test_parallel_line_reassignment_has_one_winner_and_no_deadlock(self):
        cid, lid = self.pair('SUSPENDIDO')
        targets = [self.contract(), self.contract()]
        before = self.svc.get('LINEA', str(lid))
        expected = changes.version(before)
        start = threading.Barrier(2)
        def move(target):
            values = dict(form('LINEA', before), id_contrato=target)
            start.wait(timeout=4)
            try:
                self.svc.save('LINEA', values, lid, expected, 'prueba:regresion')
                return 'guardado'
            except changes.Conflict:
                return 'conflicto'
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(move, targets))
        self.assertEqual(sorted(results), ['conflicto','guardado'])
        self.assertIn(self.svc.get('LINEA', str(lid))['id_contrato'], targets)
        self.assert_consistent()

    def test_api_rejection_leaves_no_audit_or_partial_change(self):
        cid, lid = self.pair()
        users = json.loads(os.environ['WEB_LOGIN_CONFIG'])
        app = create_app(users, {'operator':self.svc})
        with TestClient(app, raise_server_exceptions=False) as client:
            login = client.post('/api/auth/login', headers=ORIGIN, json={'username':'operador','password':users['operador']['password']})
            before = self.svc.get('CONTRATO', str(cid))
            headers = {**ORIGIN,'x-csrf-token':login.json()['csrf'],'If-Match':changes.version(before)}
            with self.svc.oracle() as conn, conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.AUDITORIA_WEB WHERE registro=:key AND entidad=\'CONTRATO\'',key=str(cid))
                count = cur.fetchone()[0]
            result = client.put('/api/entities/CONTRATO/'+str(cid), headers=headers, json={'values':dict(form('CONTRATO',before),estado='CANCELADO')})
            self.assertEqual(result.status_code, 400, result.text)
            self.assertEqual(self.svc.get('CONTRATO', str(cid)), before)
            with self.svc.oracle() as conn, conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.AUDITORIA_WEB WHERE registro=:key AND entidad=\'CONTRATO\'',key=str(cid))
                self.assertEqual(cur.fetchone()[0], count)

    def test_cancel_and_line_activation_serialize_in_both_orders(self):
        for first in ['CONTRATO','LINEA']:
            with self.subTest(first=first):
                cid, lid = self.pair()
                self.update('LINEA', lid, estado='SUSPENDIDA')
                entered, release = threading.Event(), threading.Event()
                original = self.svc.validate
                def hold(cur, name, data, key=None):
                    if name == first:
                        entered.set()
                        if not release.wait(4):
                            raise RuntimeError('La prueba no liberó la transacción')
                    return original(cur, name, data, key)
                def action(name):
                    return self.update(name, cid if name=='CONTRATO' else lid, estado='CANCELADO' if name=='CONTRATO' else 'ACTIVA')
                with patch.object(self.svc, 'validate', hold), ThreadPoolExecutor(2) as pool:
                    a = pool.submit(action, first)
                    try:
                        self.assertTrue(entered.wait(4))
                        b = pool.submit(action, 'LINEA' if first=='CONTRATO' else 'CONTRATO')
                        time.sleep(.15)
                        self.assertFalse(b.done())
                    finally:
                        release.set()
                    a.result(10)
                    with self.assertRaises(BusinessError):
                        b.result(10)
                self.assert_consistent()

    def test_activation_and_line_delete_cannot_leave_an_active_orphan(self):
        cid, lid = self.pair('SUSPENDIDO')
        entered, release = threading.Event(), threading.Event()
        original = self.svc.validate
        def hold(cur, name, data, key=None):
            if name == 'CONTRATO':
                entered.set()
                if not release.wait(4):
                    raise RuntimeError('La prueba no liberó la transacción')
            return original(cur, name, data, key)
        with patch.object(self.svc, 'validate', hold), ThreadPoolExecutor(2) as pool:
            activation = pool.submit(self.update, 'CONTRATO', cid, estado='ACTIVO')
            try:
                self.assertTrue(entered.wait(4))
                deletion = pool.submit(self.svc.delete, 'LINEA', str(lid), changes.version(self.svc.get('LINEA', str(lid))))
                time.sleep(.15)
                self.assertFalse(deletion.done())
            finally:
                release.set()
            activation.result(10)
            with self.assertRaises(BusinessError):
                deletion.result(10)
        self.assert_consistent()
