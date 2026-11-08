"""Reconciliación real, reparación con versión y coordinación de escritores web."""
import copy,json,os,threading,time,unittest,uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from bson import ObjectId
from pymongo.collection import Collection
from scripts.modelo_telecom import fixture
from tests_web.test_api import form
from web_api.server import WebService
from web_api import integrity,changes
from web_api.identity import Store

from tests_support.safety import require_isolated
from tests_support.data import fixture

class IntegrityTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  require_isolated()
  configs=json.loads(os.environ['WEB_DB_CONFIG']);cls.svc=WebService(configs['operator']);cls.reader=WebService(configs['reader'],True)
 @classmethod
 def tearDownClass(cls):cls.svc.close();cls.reader.close()
 def setUp(self):self.state=Store(test_path=':memory:');self.created=[];self.baseline=self.svc.overview()
 def tearDown(self):
  try:
   for name,key in reversed(self.created):
    row=self.svc.get(name,str(key))
    if row:self.svc.delete(name,str(key),changes.version(row),'prueba:integridad')
   self.assertEqual(self.svc.overview(),self.baseline)
  finally:self.state.close()
 def test_nested_orphans_repair_is_versioned_and_audited(self):
  _,docs=fixture();doc=copy.deepcopy(docs['reportes_incidencia'][0]);doc['_id']=ObjectId();doc['id_solicitud']=987654321;doc['recursos']={'id_antena':[987654322],'id_equipo':[987654323]}
  self.svc.db.reportes_incidencia.insert_one(doc);self.created.append(('reportes_incidencia',doc['_id']))
  result=integrity.run(self.reader,self.state,'prueba:integridad');self.assertEqual(result['status'],'ISSUES')
  findings=[f for f in result['findings'] if f['key']==str(doc['_id'])]
  self.assertEqual({f['path'] for f in findings},{'id_solicitud','recursos.id_antena.0','recursos.id_equipo.0'})
  replacements={f['path']:1 for f in findings}
  with self.assertRaises(changes.Conflict):integrity.repair(self.svc,'reportes_incidencia',str(doc['_id']),replacements,'0'*64,'prueba:integridad','Corrección temporal de prueba')
  outcome=integrity.repair(self.svc,'reportes_incidencia',str(doc['_id']),replacements,findings[0]['version'],'prueba:integridad','Corrección temporal de prueba')
  audit=self.svc.db.auditoria_web.find_one({'operacion':outcome['operation']})
  self.assertEqual(audit['usuario'],'prueba:integridad');self.assertEqual(audit['antes']['id_solicitud'],987654321);self.assertEqual(audit['despues']['id_solicitud'],1)
  self.assertFalse(any(f['key']==str(doc['_id']) for f in integrity.run(self.reader,self.state)['findings']))
 def test_station_mismatch_and_lease(self):
  _,docs=fixture();doc=copy.deepcopy(docs['eventos_red'][0]);doc.update(_id=ObjectId(),id_estacion=2,id_antena=1,id_equipo=1)
  self.svc.db.eventos_red.insert_one(doc);self.created.append(('eventos_red',doc['_id']))
  result=integrity.run(self.reader,self.state)
  self.assertTrue(any(f['key']==str(doc['_id']) and f['kind']=='ESTACION_DISTINTA' for f in result['findings']))
  self.assertTrue(self.state.lease('integrity','otro',30))
  with self.assertRaises(ValueError):integrity.run(self.reader,self.state)
  self.state.release('integrity','otro');self.assertTrue(self.state.runs())
 def test_scan_error_is_persisted_and_releases_lease(self):
  with patch.object(self.reader,'oracle',side_effect=RuntimeError('Error simulado')):result=integrity.run(self.reader,self.state)
  self.assertEqual(result['status'],'ERROR');self.assertNotIn('simulado',result['error']);self.assertTrue(self.state.lease('integrity','nuevo',30))
 def test_parent_delete_waits_and_rejects_committed_mongo_reference(self):
  tables,docs=fixture();from app.metadata import fields
  row=dict(zip(fields('ANTENA'),tables['ANTENA'][0]));values=form('ANTENA',row);values['codigo']='LOCK'+uuid.uuid4().hex[:12]
  key=self.svc.save('ANTENA',values,actor='prueba:integridad');self.created.append(('ANTENA',key))
  measurement=copy.deepcopy(docs['mediciones_senal'][0]);measurement['id_antena']=key;values=form('mediciones_senal',measurement)
  entered=threading.Event();release=threading.Event();original=Collection.insert_one
  def held(collection,*args,**kwargs):
   if collection.name=='mediciones_senal':entered.set();release.wait(4)
   return original(collection,*args,**kwargs)
  old=changes.version(self.svc.get('ANTENA',str(key)))
  with patch.object(Collection,'insert_one',held),ThreadPoolExecutor(2) as pool:
   creation=pool.submit(self.svc.save,'mediciones_senal',values)
   self.assertTrue(entered.wait(4));deletion=pool.submit(self.svc.delete,'ANTENA',str(key),old,'prueba:integridad')
   time.sleep(.2);self.assertFalse(deletion.done());release.set()
   document=creation.result(10);self.created.append(('mediciones_senal',document))
   with self.assertRaises(ValueError):deletion.result(10)

class OracleIdentityTests(unittest.TestCase):
 def test_concurrent_attempt_limit_persists_between_oracle_stores(self):
  require_isolated()
  from web_api.identity import IdentityError
  config=json.loads(os.environ['WEB_AUTH_CONFIG']);states=[Store(config),Store(config)];name='fallo.'+uuid.uuid4().hex[:12]
  try:
   def attempt(i):
    try:states[i%2].login(name,'Incorrecta aislada!','127.0.0.1')
    except IdentityError as exc:return exc.status
   with patch('web_api.identity.verify',return_value=False),ThreadPoolExecutor(4) as pool:
    statuses=list(pool.map(attempt,range(14)))
   self.assertEqual(statuses.count(401),10);self.assertEqual(statuses.count(429),4)
   with states[0].db() as run:
    self.assertEqual(run('SELECT COUNT(*) FROM auth_events WHERE action=:action AND target LIKE :target',action='ACCESO_FALLIDO',target='%'+name+'%').fetchone()[0],10)
  finally:
   for state in states:state.close()
 def test_legacy_profile_upgrades_with_concurrent_oracle_logins(self):
  require_isolated()
  from app.passwords import LEGACY,LEGACY_JSON,CURRENT_JSON,digest
  from web_api.identity import verify as original
  config=json.loads(os.environ['WEB_AUTH_CONFIG']);states=[Store(config),Store(config)];name='persona.'+uuid.uuid4().hex[:12];password='Clave temporal aislada!'
  try:
   states[0].seed({name:{'display':'Persona aislada','role':'reader','password':password,'must_change':True}})
   salt='ad'*16
   with states[0].db(True) as run:
    run('UPDATE auth_users SET salt=:salt,password_hash=:hash,password_params=:params WHERE username=:name',salt=salt,hash=digest(password,salt,LEGACY),params=LEGACY_JSON,name=name)
   barrier=threading.Barrier(2);local=threading.local()
   def synchronized(*args,**kwargs):
    result=original(*args,**kwargs)
    if not getattr(local,'seen',False):local.seen=True;barrier.wait(5)
    return result
   with patch('web_api.identity.verify',side_effect=synchronized),ThreadPoolExecutor(2) as pool:
    tasks=[pool.submit(state.login,name,password,'::1') for state in states]
    for task in tasks:
     token,user=task.result(20);self.assertTrue(user['must_change']);self.assertEqual(user['role'],'reader');states[0].logout(token,name)
   with states[0].db() as run:
    self.assertEqual(run('SELECT password_params FROM auth_users WHERE username=:name',name=name).fetchone()[0],CURRENT_JSON)
    self.assertEqual(run('SELECT COUNT(*) FROM auth_events WHERE action=:action AND actor=:name',action='ACTUALIZAR_HASH',name=name).fetchone()[0],1)
  finally:
   for state in states:state.close()
 def test_session_survives_new_store_instance(self):
  require_isolated()
  config=json.loads(os.environ['WEB_AUTH_CONFIG']);users=json.loads(os.environ['WEB_LOGIN_CONFIG']);first=Store(config);first.seed(users)
  token,user=first.login('consulta',users['consulta']['password'],'prueba-persistencia');first.close()
  second=Store(config)
  try:self.assertEqual(second.session(token)['username'],'consulta');second.logout(token,'consulta')
  finally:second.close()
