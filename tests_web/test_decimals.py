"""Decimal128 a través de lectura, versión, edición, auditoría y exportación."""
import copy
import csv
import io
import json
import os
import unittest
from datetime import datetime,timezone
from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi.testclient import TestClient
from tests_support.safety import require_isolated
from tests_support.data import fixture
from tests_web.test_api import form,ORIGIN
from web_api import changes
from web_api.server import WebService,create_app


class DecimalIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        cls.svc=WebService(json.loads(os.environ['WEB_DB_CONFIG'])['operator'])
        cls.users=json.loads(os.environ['WEB_LOGIN_CONFIG'])
        cls.app=create_app(cls.users,{'operator':cls.svc})

    @classmethod
    def tearDownClass(cls):cls.svc.close()

    def setUp(self):
        self.created=[];self.before=self.svc.overview();self.client=TestClient(self.app)
        login=self.client.post('/api/auth/login',headers=ORIGIN,json={'username':'operador','password':self.users['operador']['password']})
        self.headers={**ORIGIN,'x-csrf-token':login.json()['csrf']}

    def tearDown(self):
        try:
            for name,key in self.created:
                row=self.svc.get(name,str(key))
                self.svc.delete(name,str(key),changes.version(row),'prueba:decimal')
            self.assertEqual(self.svc.overview(),self.before)
        finally:self.client.close()

    def insert(self,name,**values):
        _,docs=fixture();row=copy.deepcopy(docs[name][0]);row.update(_id=ObjectId(),**values)
        self.svc.db[name].insert_one(row);self.created.append((name,row['_id']));return str(row['_id'])

    def test_exact_read_edit_and_audit(self):
        number='0.1234567890123456789012345678901234'
        key=self.insert('consumos_servicio',cantidad=Decimal128(number),servicio='DATOS',unidad='MB')
        path='/api/entities/consumos_servicio/'+key
        response=self.client.get(path);self.assertEqual(response.status_code,200,response.text)
        row=response.json();self.assertEqual(row['cantidad'],number)
        self.assertEqual(self.client.get('/api/entities/consumos_servicio').status_code,200)
        values=dict(form('consumos_servicio',row),origen='Origen actualizado')
        response=self.client.put(path,headers={**self.headers,'If-Match':row['_version']},json={'values':values})
        self.assertEqual(response.status_code,200,response.text)
        stored=self.svc.db.consumos_servicio.find_one({'_id':ObjectId(key)})
        self.assertEqual(stored['cantidad'].bid,Decimal128(number).bid)
        audit=self.svc.db.auditoria_web.find_one({'registro':key})
        detail=self.client.get('/api/audit/MongoDB/'+audit['id'])
        self.assertEqual(detail.status_code,200,detail.text)
        self.assertEqual(detail.json()['antes']['cantidad'],number)
        self.assertEqual(detail.json()['despues']['cantidad'],number)

    def test_opaque_json_decimal_round_trip_preserves_bson_type(self):
        number='1234567890123456789012345678901.123'
        key=self.insert('logs_tecnicos',contexto={'nested':{'lectura':Decimal128(number)},'long':9007199254740993})
        path='/api/entities/logs_tecnicos/'+key;row=self.client.get(path).json()
        self.assertEqual(row['contexto']['nested']['lectura'],{'$numberDecimal':number})
        values=dict(form('logs_tecnicos',row),mensaje='Otro mensaje',contexto=json.dumps(row['contexto']))
        response=self.client.put(path,headers={**self.headers,'If-Match':row['_version']},json={'values':values})
        self.assertEqual(response.status_code,200,response.text)
        stored=self.svc.db.logs_tecnicos.find_one({'_id':ObjectId(key)})
        self.assertEqual(stored['contexto']['nested']['lectura'].bid,Decimal128(number).bid)
        self.assertEqual(stored['contexto']['long'],9007199254740993)

    def test_editing_message_preserves_original_bson(self):
        stamp = datetime(2026, 11, 23, 15, 30, 0, 789000, tzinfo=timezone.utc)
        context = {'lecturas': [{'fecha': stamp, 'id': ObjectId()}], 'fecha_texto': stamp.isoformat()}
        key = self.insert('logs_tecnicos', contexto=context, fecha=stamp)
        collection = self.svc.db.logs_tecnicos
        before = collection.find_one({'_id': ObjectId(key)})
        path = '/api/entities/logs_tecnicos/' + key
        row = self.client.get(path).json()
        values = dict(form('logs_tecnicos', row), mensaje='Mensaje corregido')
        response = self.client.put(path, headers={**self.headers, 'If-Match': row['_version']},
                                   json={'values': values})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(collection.find_one({'_id': ObjectId(key)}), dict(before, mensaje=values['mensaje']))

    def test_reports_dossier_and_exports_handle_decimal_totals(self):
        stamp=datetime(2099,1,10,tzinfo=timezone.utc)
        for line,quantity in [(1,'1234567890123456789012345678901.123'),(1,'0.001'),(2,'0.0001')]:
            self.insert('consumos_servicio',id_linea=line,cantidad=Decimal128(quantity),servicio='DATOS',unidad='MB',fecha=stamp)
        response=self.client.get('/api/reports/consumos',params={'month':'2099-01'})
        self.assertEqual(response.status_code,200,response.text)
        data=response.json();self.assertEqual(data['total'],2)
        self.assertEqual(data['summary'][0]['value'],'1234567890123456789012345678901.1241')
        self.assertEqual(self.client.get('/api/lines/1/dossier').status_code,200)
        response=self.client.get('/api/reports/consumos/download',params={'month':'2099-01','format':'csv'})
        self.assertEqual(response.status_code,200,response.text)
        rows=list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
        self.assertTrue(any('1234567890123456789012345678901.124' in row for row in rows))
        response=self.client.get('/api/reports/consumos/download',params={'month':'2099-01','format':'pdf'})
        self.assertEqual(response.status_code,200,response.text);self.assertTrue(response.content.startswith(b'%PDF'))

    def test_input_rejects_rounding_and_preserves_large_sms_integer(self):
        _,docs=fixture();values=form('consumos_servicio',docs['consumos_servicio'][0])
        values.update(servicio='DATOS',unidad='MB')
        for number in ['0.12345678901234567890123456789012345','1E-6177','1E+6145','NaN','Infinity']:
            result=self.client.post('/api/entities/consumos_servicio',headers=self.headers,json={'values':dict(values,cantidad=number)})
            self.assertEqual(result.status_code,422,result.text)
        values.update(servicio='SMS',unidad='SMS',cantidad='9007199254740993')
        response=self.client.post('/api/entities/consumos_servicio',headers=self.headers,json={'values':values})
        self.assertEqual(response.status_code,201,response.text)
        key=response.json()['id'];self.created.append(('consumos_servicio',ObjectId(key)))
        self.assertEqual(self.client.get('/api/entities/consumos_servicio/'+key).json()['cantidad'],'9007199254740993')
        values['cantidad']='1.5'
        self.assertEqual(self.client.post('/api/entities/consumos_servicio',headers=self.headers,json={'values':values}).status_code,422)

    def test_special_imported_decimal_can_be_read_and_corrected(self):
        for imported,text in [(Decimal128('NaN'),'NaN'),(float('nan'),'NaN'),(float('inf'),'Infinity')]:
            with self.subTest(imported=text):
                key=self.insert('mediciones_senal')
                self.svc.db.mediciones_senal.update_one({'_id':ObjectId(key)},{'$set':{'metricas.rsrp_dbm':imported}})
                path='/api/entities/mediciones_senal/'+key;response=self.client.get(path)
                self.assertEqual(response.status_code,200,response.text);row=response.json()
                self.assertEqual(row['metricas']['rsrp_dbm'],text)
                values=dict(form('mediciones_senal',row),**{'metricas.rsrp_dbm':'-90.25'})
                result=self.client.put(path,headers={**self.headers,'If-Match':row['_version']},json={'values':values})
                self.assertEqual(result.status_code,200,result.text)
