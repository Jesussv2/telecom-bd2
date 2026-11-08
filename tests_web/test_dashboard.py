"""Lecturas del dashboard y sus destinos filtrados; no alteran registros de negocio."""
import json
import os
import unittest
from fastapi.testclient import TestClient
from web_api.server import WebService,create_app

from tests_support.safety import require_isolated
from tests_support.data import fixture

class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        cls.users=json.loads(os.environ['WEB_LOGIN_CONFIG'])
        cls.services={role:WebService(config,role=='reader') for role,config in json.loads(os.environ['WEB_DB_CONFIG']).items()}
        cls.app=create_app(cls.users,cls.services)
    @classmethod
    def tearDownClass(cls):
        for service in cls.services.values(): service.close()
    def setUp(self):
        self.client=TestClient(self.app,raise_server_exceptions=False)
        self.headers={'origin':'http://127.0.0.1:8770'}
    def tearDown(self):
        self.client.post('/api/auth/logout',headers=self.headers)
        self.client.close()
    def login(self,user='operador'):
        response=self.client.post('/api/auth/login',headers=self.headers,json={'username':user,'password':self.users[user]['password']})
        self.assertEqual(response.status_code,200,response.text)
        self.headers['x-csrf-token']=response.json()['csrf']
    def test_pending_filter_counts_rows_search_and_paging(self):
        self.login()
        service=self.services['operator']
        expected=sum(service.count('SOLICITUD_ATENCION',status=('estado',state)) for state in ['ABIERTA','EN_PROCESO'])
        response=self.client.get('/api/entities/SOLICITUD_ATENCION',params={'status':'PENDIENTE','page_size':7,'page':2})
        self.assertEqual(response.status_code,200,response.text)
        page=response.json()
        self.assertEqual(page['total'],expected)
        self.assertTrue(all(row['estado'] in ['ABIERTA','EN_PROCESO'] for row in page['rows']))
        self.assertEqual(page['page'],min(2,max(1,(expected+6)//7)))
        if page['rows']:
            row=page['rows'][0]
            filtered=self.client.get('/api/entities/SOLICITUD_ATENCION',params={'status':'PENDIENTE','q':row['codigo']}).json()
            self.assertTrue(any(item['id_solicitud']==row['id_solicitud'] for item in filtered['rows']))
            self.assertTrue(all(item['estado'] in ['ABIERTA','EN_PROCESO'] for item in filtered['rows']))
        for name,status in [('ANTENA','PENDIENTE'),('SOLICITUD_ATENCION',"PENDIENTE' OR 1=1"),('SOLICITUD_ATENCION','CRITICA')]:
            self.assertEqual(self.client.get('/api/entities/'+name,params={'status':status}).status_code,400)
    def test_dashboard_matches_filtered_destinations_and_line_numbers(self):
        self.login()
        data=self.client.get('/api/dashboard').json()
        pending=self.client.get('/api/entities/SOLICITUD_ATENCION?status=PENDIENTE').json()
        historical=self.client.get('/api/entities/eventos_red?status=CRITICA').json()
        self.assertEqual(data['pending'],pending['total'])
        self.assertEqual(data['critical'],historical['total'])
        self.assertTrue(all(row['severidad']=='CRITICA' for row in historical['rows']))
        for row in data['recent']:
            line=self.services['operator'].get('LINEA',str(row['id_linea']))
            self.assertEqual(row['numero_linea'],line['numero'])
            self.assertIn('fecha_apertura',row)
    def test_reader_can_open_dashboard_and_both_filtered_destinations(self):
        self.login('consulta')
        for path in ['/api/dashboard','/api/entities/SOLICITUD_ATENCION?status=PENDIENTE','/api/entities/eventos_red?status=CRITICA']:
            response=self.client.get(path)
            self.assertEqual(response.status_code,200,response.text)

if __name__=='__main__': unittest.main()
