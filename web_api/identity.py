"""Identidades y sesiones persistentes. Oracle en ejecución; SQLite solo en pruebas aisladas."""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager

import oracledb

from app.database import AUTH_SCHEMA as SCHEMA
DDL=[
 'CREATE TABLE auth_mutex (id NUMBER PRIMARY KEY)',
 'CREATE TABLE auth_users (username VARCHAR2(60) PRIMARY KEY, display VARCHAR2(120) NOT NULL, role VARCHAR2(12) NOT NULL CHECK(role IN (\'operator\',\'reader\')), admin NUMBER(1) NOT NULL, active NUMBER(1) NOT NULL, must_change NUMBER(1) NOT NULL, salt VARCHAR2(64) NOT NULL, password_hash VARCHAR2(128) NOT NULL, created NUMBER NOT NULL)',
 'CREATE TABLE auth_sessions (token_hash VARCHAR2(64) PRIMARY KEY, username VARCHAR2(60) NOT NULL REFERENCES auth_users(username), csrf VARCHAR2(100) NOT NULL, created NUMBER NOT NULL, expires NUMBER NOT NULL, seen NUMBER NOT NULL)',
 'CREATE INDEX auth_session_user ON auth_sessions(username)',
 'CREATE TABLE auth_attempts (host_hash VARCHAR2(64) PRIMARY KEY, started NUMBER NOT NULL, attempts NUMBER NOT NULL)',
 'CREATE TABLE auth_events (id VARCHAR2(36) PRIMARY KEY, occurred NUMBER NOT NULL, actor VARCHAR2(60) NOT NULL, action VARCHAR2(40) NOT NULL, target VARCHAR2(2000) NOT NULL)',
 'CREATE TABLE auth_runs (id VARCHAR2(36) PRIMARY KEY, occurred NUMBER NOT NULL, payload CLOB NOT NULL)',
 'CREATE TABLE auth_jobs (name VARCHAR2(40) PRIMARY KEY, holder VARCHAR2(36) NOT NULL, expires NUMBER NOT NULL)',
]

class IdentityError(ValueError):
 def __init__(self,message,status=400): super().__init__(message); self.status=status

def digest(password,salt):
 return hashlib.scrypt(password.encode('utf-8'),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def password_policy(password,username):
 if not 12<=len(password)<=200 or password.isspace() or username.casefold() in password.casefold():
  raise IdentityError('Usa entre 12 y 200 caracteres y evita incluir el nombre de usuario.',422)

def public(user):
 return {k:(bool(user[k]) if k in ('admin','active','must_change') else user[k]) for k in ('username','display','role','admin','active','must_change')}

class Store:
 def __init__(self,config=None,test_path=None):
  self.lock=threading.RLock(); self.test=test_path is not None
  if self.test:
   self.connection=sqlite3.connect(str(test_path),check_same_thread=False)
   self.connection.execute('PRAGMA foreign_keys=ON')
   for sql in DDL:
    try:self.connection.execute(sql)
    except sqlite3.OperationalError as exc:
     if 'already exists' not in str(exc):raise
   self.connection.execute('INSERT OR IGNORE INTO auth_mutex(id) VALUES (1)'); self.connection.commit()
  else:
   self.pool=oracledb.create_pool(user=config['user'],password=config['password'],dsn=config['dsn'],min=1,max=4,increment=1,getmode=oracledb.POOL_GETMODE_TIMEDWAIT,wait_timeout=5000,tcp_connect_timeout=5)
  self.dummy_salt=secrets.token_hex(16); self.dummy_hash=digest(secrets.token_urlsafe(32),self.dummy_salt)

 @contextmanager
 def db(self,write=False):
  with self.lock:
   conn=self.connection if self.test else self.pool.acquire()
   cur=conn.cursor()
   def execute(sql,**binds):
    if not self.test:sql=re.sub(r'\bauth_(\w+)',SCHEMA+r'.auth_\1',sql)
    if not self.test and 'payload' in binds:cur.setinputsizes(payload=oracledb.DB_TYPE_CLOB)
    cur.execute(sql,binds)
    if not self.test and 'payload' in binds:cur.setinputsizes()
    return cur
   try:
    if write:
     execute('SELECT id FROM auth_mutex WHERE id=1'+('' if self.test else ' FOR UPDATE WAIT 5'));cur.fetchone()
    yield execute
    if write:conn.commit()
   except Exception:
    conn.rollback();raise
   finally:
    cur.close()
    if not self.test:conn.close()

 @staticmethod
 def rows(cur):
  keys=[c[0].lower() for c in cur.description]
  return [dict(zip(keys,[v.read() if isinstance(v,oracledb.LOB) else v for v in row])) for row in cur.fetchall()]

 def event(self,run,actor,action,target):
  run('INSERT INTO auth_events(id,occurred,actor,action,target) VALUES (:id,:at,:actor,:action,:target)',id=str(uuid.uuid4()),at=time.time(),actor=actor,action=action,target=target)

 def seed(self,users):
  with self.db(True) as run:
   for name,data in users.items():
    if run('SELECT username FROM auth_users WHERE username=:name',name=name).fetchone():continue
    self._insert(run,name,data['display'],data['role'],data['password'],data.get('admin',False),data.get('must_change',False))
    self.event(run,'instalacion','CREAR_USUARIO',name)

 def _insert(self,run,name,display,role,password,admin=False,must_change=True):
  salt=secrets.token_hex(16)
  run('INSERT INTO auth_users(username,display,role,admin,active,must_change,salt,password_hash,created) VALUES (:name,:display,:role,:admin,1,:change,:salt,:hash,:at)',name=name,display=display,role=role,admin=int(admin),change=int(must_change),salt=salt,hash=digest(password,salt),at=time.time())

 def login(self,name,password,host):
  now=time.time(); host=hashlib.sha256(host.encode()).hexdigest()
  with self.db(True) as run:
   run('DELETE FROM auth_attempts WHERE started<:cut',cut=now-60)
   found=run('SELECT attempts FROM auth_attempts WHERE host_hash=:host',host=host).fetchone()
   if found and found[0]>=10:raise IdentityError('Demasiados intentos. Espera un minuto.',429)
   if found:run('UPDATE auth_attempts SET attempts=attempts+1 WHERE host_hash=:host',host=host)
   else:run('INSERT INTO auth_attempts(host_hash,started,attempts) VALUES (:host,:now,1)',host=host,now=now)
  with self.db() as run:rows=self.rows(run('SELECT * FROM auth_users WHERE username=:name',name=name))
  user=rows[0] if rows else None
  valid=hmac.compare_digest(digest(password,user['salt'] if user else self.dummy_salt),user['password_hash'] if user else self.dummy_hash)
  if not valid or not user or not user['active']:raise IdentityError('Usuario o contraseña incorrectos.',401)
  token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32)
  with self.db(True) as run:
   # Se vuelve a verificar bajo bloqueo tras el hash, por una posible revocación.
   latest=self.rows(run('SELECT * FROM auth_users WHERE username=:name',name=name))[0]
   if not latest['active'] or latest['password_hash']!=user['password_hash']:raise IdentityError('Usuario o contraseña incorrectos.',401)
   run('DELETE FROM auth_sessions WHERE expires<:now OR seen<:idle',now=now,idle=now-1800)
   if run('SELECT COUNT(*) FROM auth_sessions').fetchone()[0]>=1000:raise IdentityError('Hay demasiadas sesiones activas.',429)
   run('INSERT INTO auth_sessions(token_hash,username,csrf,created,expires,seen) VALUES (:hash,:name,:csrf,:now,:expires,:now)',hash=hashlib.sha256(token.encode()).hexdigest(),name=name,csrf=csrf,now=now,expires=now+28800)
   run('DELETE FROM auth_attempts WHERE host_hash=:host',host=host)
   self.event(run,name,'INICIAR_SESION',name)
  return token,{**public(latest),'csrf':csrf}

 def session(self,token):
  now=time.time();key=hashlib.sha256(token.encode()).hexdigest()
  with self.db() as run:
   rows=self.rows(run('SELECT u.*,s.csrf,s.seen FROM auth_sessions s JOIN auth_users u ON u.username=s.username WHERE s.token_hash=:hash AND s.expires>:now AND s.seen>:idle AND u.active=1',hash=key,now=now,idle=now-1800))
  if not rows:raise IdentityError('Tu sesión terminó. Inicia sesión de nuevo.',401)
  user=rows[0]
  if now-user['seen']>60:
   with self.db(True) as run:run('UPDATE auth_sessions SET seen=:now WHERE token_hash=:hash',now=now,hash=key)
  return {**public(user),'csrf':user['csrf']}

 def logout(self,token,actor):
  with self.db(True) as run:
   run('DELETE FROM auth_sessions WHERE token_hash=:hash',hash=hashlib.sha256(token.encode()).hexdigest());self.event(run,actor,'CERRAR_SESION',actor)

 def users(self):
  with self.db() as run:return [public(r) for r in self.rows(run('SELECT * FROM auth_users ORDER BY username'))]

 def create_user(self,name,display,role,admin,password,actor):
  name=name.strip().lower();display=display.strip()
  if not re.fullmatch(r'[a-z][a-z0-9._-]{2,59}',name) or not 2<=len(display)<=120 or role not in ('operator','reader'):raise IdentityError('Revisa usuario, nombre y rol.',422)
  password_policy(password,name)
  with self.db(True) as run:
   if run('SELECT username FROM auth_users WHERE username=:name',name=name).fetchone():raise IdentityError('El usuario ya existe.',409)
   self._insert(run,name,display,role,password,admin);self.event(run,actor,'CREAR_USUARIO',name)
  return name

 def update_user(self,name,display,role,admin,active,actor):
  if not 2<=len(display.strip())<=120 or role not in ('operator','reader'):raise IdentityError('Revisa nombre y rol.',422)
  with self.db(True) as run:
   rows=self.rows(run('SELECT * FROM auth_users WHERE username=:name',name=name))
   if not rows:raise IdentityError('El usuario no existe.',404)
   old=rows[0]
   if old['active'] and old['admin'] and not (active and admin):
    if run('SELECT COUNT(*) FROM auth_users WHERE active=1 AND admin=1').fetchone()[0]<=1:raise IdentityError('Debe permanecer al menos un administrador activo.',409)
   run('UPDATE auth_users SET display=:display,role=:role,admin=:admin,active=:active WHERE username=:name',display=display.strip(),role=role,admin=int(admin),active=int(active),name=name)
   run('DELETE FROM auth_sessions WHERE username=:name',name=name)
   self.event(run,actor,'ACTUALIZAR_USUARIO',name)

 def password(self,name,new,actor,current=None):
  password_policy(new,name)
  with self.db(True) as run:
   rows=self.rows(run('SELECT * FROM auth_users WHERE username=:name',name=name))
   if not rows:raise IdentityError('El usuario no existe.',404)
   old=rows[0]
   if current is not None and not hmac.compare_digest(digest(current,old['salt']),old['password_hash']):raise IdentityError('La contraseña actual no es correcta.',400)
   if hmac.compare_digest(digest(new,old['salt']),old['password_hash']):raise IdentityError('Elige una contraseña diferente.',422)
   salt=secrets.token_hex(16)
   run('UPDATE auth_users SET salt=:salt,password_hash=:hash,must_change=:change WHERE username=:name',salt=salt,hash=digest(new,salt),change=int(current is None),name=name)
   run('DELETE FROM auth_sessions WHERE username=:name',name=name)
   self.event(run,actor,'CAMBIAR_CLAVE' if current is not None else 'RESTABLECER_CLAVE',name)

 def lease(self,name,holder,seconds):
  with self.db(True) as run:
   row=run('SELECT holder,expires FROM auth_jobs WHERE name=:name',name=name).fetchone()
   if row and row[1]>time.time():return False
   if row:run('UPDATE auth_jobs SET holder=:holder,expires=:expires WHERE name=:name',holder=holder,expires=time.time()+seconds,name=name)
   else:run('INSERT INTO auth_jobs(name,holder,expires) VALUES (:name,:holder,:expires)',name=name,holder=holder,expires=time.time()+seconds)
  return True

 def release(self,name,holder):
  with self.db(True) as run:run('DELETE FROM auth_jobs WHERE name=:name AND holder=:holder',name=name,holder=holder)

 def save_run(self,payload):
  with self.db(True) as run:
   text=json.dumps(payload,ensure_ascii=False)
   # El informe se acota a 100 hallazgos para conservar un tamaño controlado.
   if len(text.encode('utf-8'))>30000:raise IdentityError('El informe de consistencia supera el límite permitido.')
   run('INSERT INTO auth_runs(id,occurred,payload) VALUES (:id,:at,:payload)',id=payload['id'],at=time.time(),payload=text)

 def runs(self):
  with self.db() as run:
   cur=run('SELECT payload FROM auth_runs ORDER BY occurred DESC'); rows=cur.fetchmany(20)
   return [json.loads(row[0].read() if isinstance(row[0],oracledb.LOB) else row[0]) for row in rows]

 def close(self):
  if getattr(self,'closed',False):return
  self.closed=True
  if self.test:self.connection.close()
  else:self.pool.close(force=True)

 def __del__(self):
  if getattr(self,'test',False):
   try:self.close()
   except Exception:pass
