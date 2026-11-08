"""Búsqueda comercial enlazada y contenido del expediente, sin modificar datos."""
import json,os,unittest
from fastapi.testclient import TestClient
from web_api.server import WebService,create_app
from tests_web.test_api import ORIGIN

from tests_support.safety import require_isolated
from tests_support.data import fixture

class DossierTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  require_isolated()
  cls.svc=WebService(json.loads(os.environ['WEB_DB_CONFIG'])['reader'],True)
  cls.users=json.loads(os.environ['WEB_LOGIN_CONFIG']);cls.app=create_app(cls.users,{'reader':cls.svc})
 @classmethod
 def tearDownClass(cls):cls.svc.close()
 def test_search_by_phone_client_document_and_pagination(self):
  first=self.svc.line_search();second=self.svc.line_search(page=1)
  self.assertEqual(len(first['rows']),15);self.assertTrue(first['more']);self.assertFalse({r['id'] for r in first['rows']}&{r['id'] for r in second['rows']})
  row=first['rows'][0]
  for term in [row['numero'],row['cliente'],row['documento']]:self.assertIn(row['id'],[r['id'] for r in self.svc.line_search(term)['rows']])
  self.assertEqual(self.svc.line_search("' OR 1=1 --")['rows'],[])
 def test_reader_endpoint_and_dossier_commercial_data(self):
  with TestClient(self.app) as client:
   self.assertEqual(client.get('/api/lines/search').status_code,401)
   client.post('/api/auth/login',headers=ORIGIN,json={'username':'consulta','password':self.users['consulta']['password']})
   row=client.get('/api/lines/search').json()['rows'][0]
   data=client.get(f"/api/lines/{row['id']}/dossier").json()
   for key in ['cliente','linea','plan','documento','contrato','pagos','consumo_por_servicio','conexiones','solicitudes','informes']:self.assertIn(key,data)
   self.assertEqual(data['cliente'],row['cliente']);self.assertEqual(data['documento'],row['documento']);self.assertEqual(data['linea'],row['numero'])
   self.assertTrue(all('antena' in r for r in data['conexiones']))
   self.assertEqual(client.get('/api/lines/search?page=-1').status_code,422)
