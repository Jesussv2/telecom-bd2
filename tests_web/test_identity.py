"""Casos de seguridad y persistencia; almacenamiento temporal sin tocar cuentas reales."""
import hashlib
import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from web_api.identity import Store,IdentityError
from web_api.server import create_app

USERS={'ana.prueba':{'display':'Ana Prueba','role':'operator','admin':True,'password':'ClaveInicialPrueba92!'},'lector.prueba':{'display':'Lector Prueba','role':'reader','password':'ClaveConsultaPrueba93!'}}
ORIGIN={'origin':'http://127.0.0.1:8770'}

class IdentityTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'identidades.db';self.state=Store(test_path=self.path);self.state.seed(USERS)
 def tearDown(self):self.state.close();self.temp.cleanup()
 def login(self,name='ana.prueba'):return self.state.login(name,USERS[name]['password'],'test')
 def test_persistence_and_tokens_are_hashed(self):
  token,user=self.login();self.state.close();self.state=Store(test_path=self.path)
  self.assertEqual(self.state.session(token)['username'],'ana.prueba')
  self.state.seed({'ana.prueba':dict(USERS['ana.prueba'],password='ClaveQueNoDebeReemplazar!')})
  self.login()
  raw=self.path.read_bytes();self.assertNotIn(token.encode(),raw);self.assertNotIn(USERS['ana.prueba']['password'].encode(),raw)
  with self.state.db() as run:self.assertEqual(run('SELECT token_hash FROM auth_sessions WHERE token_hash=:key',key=hashlib.sha256(token.encode()).hexdigest()).fetchone()[0],hashlib.sha256(token.encode()).hexdigest())
 def test_disable_and_change_role_revoke_every_session(self):
  a,_=self.login('lector.prueba');b,_=self.login('lector.prueba')
  self.state.update_user('lector.prueba','Lector Prueba','operator',False,True,'ana.prueba')
  for token in [a,b]:
   with self.assertRaises(IdentityError):self.state.session(token)
  c,_=self.login('lector.prueba');self.state.update_user('lector.prueba','Lector Prueba','reader',False,False,'ana.prueba')
  with self.assertRaises(IdentityError):self.state.session(c)
  with self.assertRaises(IdentityError):self.login('lector.prueba')
 def test_last_administrator_and_immutable_username(self):
  with self.assertRaises(IdentityError) as e:self.state.update_user('ana.prueba','Ana','operator',False,True,'ana.prueba')
  self.assertEqual(e.exception.status,409)
  self.state.create_user('luis.prueba','Luis Prueba','reader',False,'ClaveSegundaPersona92!','ana.prueba')
  with self.assertRaises(IdentityError):self.state.create_user('luis.prueba','Luis','reader',False,'ClaveOtraPersona92!','ana.prueba')
 def test_password_change_reset_and_expiry(self):
  token,_=self.login();self.state.password('ana.prueba','NuevaClavePersonalSegura!','ana.prueba',USERS['ana.prueba']['password'])
  with self.assertRaises(IdentityError):self.state.session(token)
  with self.assertRaises(IdentityError):self.login()
  token,user=self.state.login('ana.prueba','NuevaClavePersonalSegura!','test');self.assertFalse(user['must_change'])
  self.state.password('ana.prueba','ClaveTemporalDiferente!','ana.prueba');token,user=self.state.login('ana.prueba','ClaveTemporalDiferente!','test');self.assertTrue(user['must_change'])
  with self.state.db(True) as run:run('UPDATE auth_sessions SET seen=:old',old=time.time()-1801)
  with self.assertRaises(IdentityError):self.state.session(token)
 def test_attempt_limit_persists(self):
  for i in range(10):
   with self.assertRaises(IdentityError) as e:self.state.login('inexistente','contraseña incorrecta','otra-ip')
   self.assertEqual(e.exception.status,401)
  self.state.close();self.state=Store(test_path=self.path)
  with self.assertRaises(IdentityError) as e:self.state.login('inexistente','contraseña incorrecta','otra-ip')
  self.assertEqual(e.exception.status,429)
 def test_api_permissions_csrf_and_forced_change(self):
  app=create_app(USERS,{},self.state)
  with TestClient(app) as c:
   response=c.post('/api/auth/login',headers=ORIGIN,json={'username':'lector.prueba','password':USERS['lector.prueba']['password']});headers={**ORIGIN,'x-csrf-token':response.json()['csrf']}
   self.assertEqual(c.get('/api/users').status_code,403)
   self.assertEqual(c.post('/api/integrity/run',headers=headers).status_code,403)
   c.post('/api/auth/logout',headers=headers)
   response=c.post('/api/auth/login',headers=ORIGIN,json={'username':'ana.prueba','password':USERS['ana.prueba']['password']});headers={**ORIGIN,'x-csrf-token':response.json()['csrf']}
   self.assertEqual(c.get('/api/users').status_code,200)
   body={'username':'nueva.persona','display':'Nueva Persona','role':'reader','password':'ClaveNuevaPersona92!'}
   self.assertEqual(c.post('/api/users',headers=ORIGIN,json=body).status_code,403)
   self.assertEqual(c.post('/api/users',headers=headers,json=body).status_code,201)
   c.post('/api/auth/logout',headers=headers)
   response=c.post('/api/auth/login',headers=ORIGIN,json={'username':'nueva.persona','password':body['password']});headers={**ORIGIN,'x-csrf-token':response.json()['csrf']}
   self.assertEqual(c.get('/api/auth/me').status_code,200)
   self.assertEqual(c.get('/api/meta').status_code,403)
   self.assertEqual(c.post('/api/auth/password',headers=headers,json={'current':body['password'],'password':'NuevaClaveElegidaPersonal!'}).status_code,200)
   self.assertEqual(c.get('/api/auth/me').status_code,401)
