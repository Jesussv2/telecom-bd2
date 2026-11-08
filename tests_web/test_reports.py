from app.database import BUSINESS_SCHEMA as SCHEMA
import csv,io,json,os,unittest,uuid
import oracledb
from datetime import timezone
from decimal import Decimal
from fastapi.testclient import TestClient
from scripts.modelo_telecom import fixture
from app.metadata import fields,LIMA
from web_api.server import WebService,create_app
from web_api.reports import month_range
from web_api.report_export import csv_bytes
from web_api.geography import catalog
from web_api.changes import version
from tests_web.test_api import form,ORIGIN

from tests_support.safety import require_isolated
from tests_support.data import fixture

class ReportsTests(unittest.TestCase):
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
        self.client=TestClient(self.app,raise_server_exceptions=False);self.created=[]
        self.before=self.services['operator'].overview();self.login()
    def tearDown(self):
        try:
            for name,key in reversed(self.created):self.services['operator'].delete(name,key,expected=version(self.services['operator'].get(name,key)),actor='prueba:limpieza')
            self.assertEqual(self.services['operator'].overview(),self.before)
        finally:self.client.close()
    def login(self,user='operador'):
        response=self.client.post('/api/auth/login',headers=ORIGIN,json={'username':user,'password':self.users[user]['password']})
        self.assertEqual(response.status_code,200,response.text);self.headers={**ORIGIN,'X-CSRF-Token':response.json()['csrf']}
    def conditional(self,name,key):
        return {**self.headers,'If-Match':self.get(f'/api/entities/{name}/{key}')['_version']}
    def get(self,url,**params):
        response=self.client.get(url,params=params);self.assertEqual(response.status_code,200,response.text);return response.json()
    def test_catalog_hierarchy_and_sample_locations(self):
        data=self.get('/api/geography')
        self.assertEqual(len(data['rows']),data['source']['distritos'])
        self.assertEqual(data['source']['version'],'2026')
        row=self.get('/api/entities/ESTACION_BASE/1')
        self.assertEqual((row['departamento'],row['provincia'],row['ubigeo']),('15','1501','150122'))
        callao=self.get('/api/entities/ESTACION_BASE/9')
        self.assertEqual(callao['ubigeo'],'070101')
        self.assertEqual(callao['provincia_nombre'],'Prov. Const. del Callao')
        with self.services['operator'].oracle() as conn,conn.cursor() as cur:
            with self.assertRaises(oracledb.Error): cur.execute(f'UPDATE {SCHEMA}.UBIGEO_PERU SET distrito=distrito WHERE 1=0')
    def test_station_geography_validation_atomicity_and_delete(self):
        rows,_=fixture();values=form('ESTACION_BASE',dict(zip(fields('ESTACION_BASE'),rows['ESTACION_BASE'][0])))
        values.update(codigo='GEO-'+uuid.uuid4().hex[:10],nombre='Estación temporal')
        invalid=dict(values,departamento='04',provincia='0401')
        response=self.client.post('/api/entities/ESTACION_BASE',headers=self.headers,json={'values':invalid})
        self.assertEqual(response.status_code,422,response.text);self.assertIn('ubigeo',response.json()['errors'])
        response=self.client.post('/api/entities/ESTACION_BASE',headers=self.headers,json={'values':values})
        self.assertEqual(response.status_code,201,response.text);key=response.json()['id'];self.created.append(('ESTACION_BASE',key))
        self.assertEqual(self.get('/api/entities/ESTACION_BASE/'+str(key))['ubigeo'],'150122')
        values.update(departamento='04',provincia='0401',ubigeo='040101')
        response=self.client.put('/api/entities/ESTACION_BASE/'+str(key),headers=self.conditional('ESTACION_BASE',key),json={'values':values})
        self.assertEqual(response.status_code,200,response.text)
        saved=self.get('/api/entities/ESTACION_BASE/'+str(key));self.assertEqual(saved['distrito'],'Arequipa');self.assertEqual(saved['departamento_nombre'],'Arequipa')
        self.assertEqual(self.client.delete('/api/entities/ESTACION_BASE/'+str(key),headers=self.conditional('ESTACION_BASE',key)).status_code,200);self.created.clear()
        with self.services['operator'].oracle() as conn,conn.cursor() as cur:
            cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.ESTACION_UBIGEO WHERE id_estacion=:key',key=key);self.assertEqual(cur.fetchone()[0],0)
    def test_geographic_filters_and_pagination(self):
        from scripts.datos_peru import LOCATIONS
        rows,_=fixture()
        expected=sum(LOCATIONS[(row[0]-1)%30][2]=='Lima' for row in rows['ESTACION_BASE'])
        for name in ['ESTACION_BASE','ANTENA','EQUIPO','eventos_red','mediciones_senal','registros_conexion','logs_tecnicos','reportes_incidencia']:
            page=self.get('/api/entities/'+name,geo='15',page_size=100)
            self.assertEqual(page['total'],expected,name)
        first=self.get('/api/entities/ESTACION_BASE',geo='15',page_size=2)
        second=self.get('/api/entities/ESTACION_BASE',geo='15',page_size=2,page=2)
        self.assertFalse({r['id_estacion'] for r in first['rows']}&{r['id_estacion'] for r in second['rows']})
        expected_district=sum((row[0]-1)%30==0 for row in rows['ESTACION_BASE'])
        self.assertEqual(self.get('/api/entities/ESTACION_BASE',geo='150122')['total'],expected_district)
        self.assertEqual(self.get('/api/entities/ESTACION_BASE',geo='pending')['total'],0)
        response=self.client.get('/api/entities/ESTACION_BASE',params={'geo':'99'});self.assertEqual(response.status_code,422,response.text)
    def test_payment_month_uses_lima_and_excludes_annulled_from_revenue(self):
        rows,_=fixture();expected=[r for r in rows['PAGO'] if r[3].replace(tzinfo=timezone.utc).astimezone(LIMA).strftime('%Y-%m')=='2026-09']
        data=self.get('/api/reports/pagos',month='2026-09')
        self.assertEqual(data['total'],len(expected))
        amount=sum((Decimal(str(r[5])) for r in expected),Decimal(0))
        self.assertEqual(Decimal(str(data['summary'][0]['value'])),amount)
        self.assertEqual(self.get('/api/reports/pagos',month='2026-09',state='ANULADO')['summary'][0]['value'],'0.00')
        start,end=month_range('2026-10');self.assertEqual(start.hour,5);self.assertEqual((end.month,end.day,end.hour),(11,1,5))
        self.assertEqual(self.client.get('/api/reports/pagos',params={'month':'2026-13'}).status_code,422)
    def test_consumption_units_and_pending_requests(self):
        rows,docs=fixture()
        selected=[row for row in docs['consumos_servicio'] if row['fecha'].astimezone(LIMA).strftime('%Y-%m')=='2026-10']
        expected={unit:sum(row['cantidad'] for row in selected if row['unidad']==unit) for unit in {row['unidad'] for row in selected}}
        data=self.get('/api/reports/consumos',month='2026-10');self.assertEqual(data['total'],len(selected))
        self.assertEqual({r['unit']:Decimal(str(r['value'])) for r in data['summary']},expected)
        self.assertEqual(self.get('/api/reports/consumos',month='2026-09')['total'],0)
        self.assertEqual(self.get('/api/reports/solicitudes')['total'],sum(row[6] in ('ABIERTA','EN_PROCESO') for row in rows['SOLICITUD_ATENCION']))
        self.assertEqual(self.get('/api/reports/solicitudes',state='CERRADA')['total'],sum(row[6]=='CERRADA' for row in rows['SOLICITUD_ATENCION']))
    def test_events_combine_zone_station_and_type(self):
        _,docs=fixture()
        expected=sum(row['tipo']=='FALLO_ANTENA' and (row['id_estacion']-1)%30<8 for row in docs['eventos_red'])
        data=self.get('/api/reports/eventos',month='2026-10',geo='15')
        self.assertEqual(data['total'],expected)
        self.assertTrue(all(r['tipo']=='FALLO_ANTENA' for r in data['rows']))
        self.assertEqual(self.get('/api/reports/eventos',geo='15',station=1,state='')['total'],1)
        self.assertEqual(self.get('/api/reports/eventos',geo='04',station=1,state='')['total'],0)
        self.assertEqual(self.client.get('/api/reports/pagos',params={'geo':'15'}).status_code,422)
    def test_downloads_match_filters_and_reader_can_export(self):
        self.login('consulta')
        for kind in ['pagos','consumos','solicitudes','eventos']:
            data=self.get('/api/reports/'+kind)
            response=self.client.get('/api/reports/'+kind+'/download',params={'format':'csv'})
            self.assertEqual(response.status_code,200,response.text)
            records=list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
            self.assertEqual(len(records)-1,data['total']);self.assertTrue(response.content.startswith(b'\xef\xbb\xbf'))
            response=self.client.get('/api/reports/'+kind+'/download',params={'format':'pdf'})
            self.assertEqual(response.status_code,200,response.text);self.assertTrue(response.content.startswith(b'%PDF'))
            self.assertIn('.pdf',response.headers['content-disposition'])
        with TestClient(self.app) as anonymous:self.assertEqual(anonymous.get('/api/reports/pagos/download').status_code,401)
    def test_csv_cells_are_not_executable_formulas(self):
        report={'columns':[{'key':'name','label':'Nombre'}],'rows':[{'name':'=1+1'},{'name':'+CMD'},{'name':' @test'},{'name':'Ana, Rosa'}]}
        parsed=list(csv.reader(io.StringIO(csv_bytes(report).decode('utf-8-sig'))))
        self.assertEqual(parsed[1][0],"'=1+1");self.assertEqual(parsed[4][0],'Ana, Rosa')
