"""Consultas y rechazos reales en destinos efímeros, sin alterar la demostración."""
import json
import os
import unittest
import uuid
from fastapi.testclient import TestClient
from tests_support.safety import require_isolated
from tests_support.data import fixture
from tests_web.test_api import form, ORIGIN
from web_api.server import WebService,create_app
from web_api.identity import Store
from web_api.changes import version
from app.metadata import fields


class FormFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        configs=json.loads(os.environ['WEB_DB_CONFIG']);cls.users=json.loads(os.environ['WEB_LOGIN_CONFIG'])
        cls.services={role:WebService(config,role=='reader') for role,config in configs.items()}
        cls.state=Store(test_path=':memory:');cls.app=create_app(cls.users,cls.services,cls.state)

    @classmethod
    def tearDownClass(cls):
        cls.state.close()
        for service in cls.services.values():service.close()

    def setUp(self):
        self.client=TestClient(self.app,raise_server_exceptions=False);self.created=[]
        result=self.client.post('/api/auth/login',headers=ORIGIN,json={'username':'operador','password':self.users['operador']['password']})
        self.assertEqual(result.status_code,200)
        self.headers={**ORIGIN,'x-csrf-token':result.json()['csrf']}

    def tearDown(self):
        for name,key in reversed(self.created):
            row=self.services['operator'].get(name,str(key))
            if row:self.services['operator'].delete(name,str(key),version(row),'prueba:limpieza')
        self.client.close()

    def test_contract_choices_match_name_document_code_and_explain_limit(self):
        tables,_=fixture();client=dict(zip(fields('CLIENTE'),tables['CLIENTE'][0]));contract=dict(zip(fields('CONTRATO'),tables['CONTRATO'][0]))
        for query in [client['nombre'].split(' ')[0],client['numero_documento'],contract['codigo']]:
            body=self.client.get('/api/choices/CONTRATO',params={'q':query,'limit':50}).json()
            self.assertTrue(body['matches'])
            self.assertTrue(any(key==contract['id_contrato'] and client['nombre'] in text and client['numero_documento'] in text and 'Línea ' in text for key,text in body['matches']))
        body=self.client.get('/api/choices/CONTRATO?limit=5').json()
        self.assertTrue(body['more']);self.assertEqual(body['limit'],5);self.assertEqual(len(body['matches']),5)
        body=self.client.get('/api/choices/CONTRATO',params={'q':'zzzzsincoincidencia','selected':1}).json()
        self.assertEqual(body['matches'],[]);self.assertEqual(body['selected_choice'][0],1);self.assertEqual(body['choices'][0][0],1)

    def test_details_resolve_references_and_keep_data_version_separate(self):
        body=self.client.get('/api/entities/CONTRATO/1/details').json();raw=self.client.get('/api/entities/CONTRATO/1').json()
        self.assertEqual(body['row'],raw)
        self.assertIn('S/',body['references']['id_plan'][str(raw['id_plan'])])
        self.assertIn('DNI',body['references']['id_cliente'][str(raw['id_cliente'])])
        self.assertNotIn('references',raw)
        self.assertEqual(self.client.get('/api/entities/CONTRATO/999999999/details').status_code,404)

    def test_incident_details_resolve_each_resource_and_describe_editors(self):
        row=self.services['operator'].list('reportes_incidencia',limit=1)[0]
        body=self.client.get('/api/entities/reportes_incidencia/'+str(row['_id'])+'/details').json()
        self.assertTrue(body['references']['recursos.id_antena']);self.assertTrue(body['references']['recursos.id_equipo'])
        descriptors=self.client.get('/api/meta').json()['entities']['reportes_incidencia']['fields']
        self.assertEqual(descriptors['recursos.id_antena']['item_ref'][0],'ANTENA')

    def test_nested_failure_returns_field_errors_without_writing(self):
        _,docs=fixture();values=form('reportes_incidencia',docs['reportes_incidencia'][0]);values['acciones']=[{'fecha':'incorrecta','descripcion':'Hecho','autor':''}]
        values['evidencias']=[{'nombre':'Foto','ruta':'','tipo':'imagen'}]
        before=self.services['operator'].db.reportes_incidencia.count_documents({})
        result=self.client.post('/api/entities/reportes_incidencia',headers=self.headers,json={'values':values})
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(set(result.json()['errors']),{'acciones.0.fecha','acciones.0.autor','evidencias.0.ruta'})
        self.assertEqual(self.services['operator'].db.reportes_incidencia.count_documents({}),before)

    def test_audited_record_without_dependencies_can_be_deleted(self):
        tables,_=fixture();values=form('CLIENTE',dict(zip(fields('CLIENTE'),tables['CLIENTE'][0])))
        suffix=uuid.uuid4().int%10000000
        values.update(numero_documento=str(80000000+suffix),telefono_contacto=f'+5194{suffix:07d}')
        result=self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':values});self.assertEqual(result.status_code,201,result.text)
        key=result.json()['id'];self.created.append(('CLIENTE',key))
        row=self.client.get('/api/entities/CLIENTE/'+str(key)).json()
        result=self.client.delete('/api/entities/CLIENTE/'+str(key),headers={**self.headers,'If-Match':row['_version']})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(self.client.get('/api/entities/CLIENTE/'+str(key)).status_code,404)
        self.assertGreaterEqual(self.client.get('/api/audit',params={'entity':'CLIENTE','record':key}).json()['total'],2)

    def test_dependencies_block_deletion_and_preserve_the_record(self):
        row=self.client.get('/api/entities/CLIENTE/1').json()
        result=self.client.delete('/api/entities/CLIENTE/1',headers={**self.headers,'If-Match':row['_version']})
        self.assertEqual(result.status_code,400,result.text)
        self.assertIn('dependencias',result.json()['detail'].lower())
        self.assertEqual(self.client.get('/api/entities/CLIENTE/1').status_code,200)
