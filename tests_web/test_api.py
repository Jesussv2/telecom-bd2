"""Pruebas de integración contra las bases locales. Limpian sus registros de prueba."""
import json
import os
import unittest
import uuid
from fastapi.testclient import TestClient
from app.metadata import fields
from scripts.modelo_telecom import TABLES,COLLECTIONS
from web_api.server import create_app,safe,WebService
from web_api.changes import version

ORIGIN={'origin':'http://127.0.0.1:8770'}

def nested(record,path):
    for part in path.split('.'):
        if not isinstance(record,dict): return None
        record=record.get(part)
    return record

def form(name,row):
    values={path:safe(nested(row,path)) for path,spec in fields(name).items() if not spec.get('readonly') and nested(row,path) is not None}
    if name=='ESTACION_BASE': values.update({key:row.get(key,default) for key,default in [('departamento','15'),('provincia','1501'),('ubigeo','150122')]})
    return values

from tests_support.safety import require_isolated
from tests_support.data import fixture
from tests_support.lifecycle import prepare_line_removal

class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolated()
        cls.users=json.loads(os.environ['WEB_LOGIN_CONFIG'])
        cls.config=json.loads(os.environ['WEB_DB_CONFIG'])
        cls.services={role:WebService(config,role=='reader') for role,config in cls.config.items()}
        cls.app=create_app(cls.users,cls.services)
    @classmethod
    def tearDownClass(cls):
        for service in cls.services.values(): service.close()
    def setUp(self):
        self.client=TestClient(self.app,raise_server_exceptions=False)
        self.created=[]
        self.baseline=self.services['operator'].overview()
        self.tag='W'+uuid.uuid4().hex[:10]
        self.numeric=uuid.uuid4().int%10000000
        self.document=f'{80000000+self.numeric:08d}'
        self.mobile=f'{910000000+self.numeric:09d}'
    def tearDown(self):
        try:
            for name,key in reversed(self.created):
                if name=='LINEA': prepare_line_removal(self.services['operator'],key)
                self.services['operator'].delete(name,key,expected=version(self.services['operator'].get(name,key)),actor='prueba:limpieza')
            self.assertEqual(self.services['operator'].overview(),self.baseline)
        finally: self.client.close()
    def login(self,username='operador'):
        response=self.client.post('/api/auth/login',headers=ORIGIN,json={'username':username,'password':self.users[username]['password']})
        self.assertEqual(response.status_code,200,response.text)
        self.headers={**ORIGIN,'x-csrf-token':response.json()['csrf']}
        return response
    def conditional(self,name,key):
        return {**self.headers,'If-Match':self.client.get(f'/api/entities/{name}/{key}').json()['_version']}
    def create(self,name,values):
        response=self.client.post('/api/entities/'+name,headers=self.headers,json={'values':values})
        self.assertEqual(response.status_code,201,response.text)
        key=response.json()['id']; self.created.append((name,key)); return key
    def test_authentication_csrf_and_logout(self):
        self.assertEqual(self.client.get('/api/dashboard').status_code,401)
        self.assertEqual(self.client.post('/api/auth/login',json={'username':'operador','password':'incorrecta'}).status_code,403)
        self.assertEqual(self.client.post('/api/auth/login',headers=ORIGIN,json={'username':'operador','password':'incorrecta'}).status_code,401)
        response=self.login()
        self.assertIn('HttpOnly',response.headers['set-cookie'])
        self.assertIn('SameSite=strict',response.headers['set-cookie'])
        self.assertEqual(self.client.post('/api/entities/CLIENTE',headers=ORIGIN,json={'values':{}}).status_code,403)
        self.assertEqual(self.client.get('/api/auth/me').json()['role'],'operator')
        self.assertEqual(self.client.get('/api/openapi').status_code,200)
        self.assertEqual(self.client.post('/api/auth/logout',headers=self.headers).status_code,200)
        self.assertEqual(self.client.get('/api/auth/me').status_code,401)
    def test_reader_is_enforced_by_api_and_database(self):
        self.login('consulta')
        self.assertEqual(self.client.get('/api/dashboard').status_code,200)
        for method,path,body in [('post','/api/entities/CLIENTE',{'values':{}}),('put','/api/entities/CLIENTE/1',{'values':{}}),('delete','/api/entities/CLIENTE/1',None),('post','/api/contracts',{'contract':{},'line':{}})]:
            response=self.client.request(method,path,headers=self.headers,json=body)
            self.assertEqual(response.status_code,403,response.text)
        self.assertEqual(self.services['reader'].oracle_user,self.config['reader']['oracle_user'])
        self.assertTrue(self.services['reader'].readonly)
    def test_every_module_paging_filters_and_dossier(self):
        self.login()
        meta=self.client.get('/api/meta').json(); self.assertEqual(len(meta['entities']),15)
        for name in list(TABLES)+list(COLLECTIONS):
            page=self.client.get('/api/entities/'+name,params={'page_size':10}).json()
            self.assertEqual(page['total'],self.baseline[name]); self.assertEqual(len(page['rows']),10)
            key=page['rows'][0][meta['entities'][name]['primary']]
            response=self.client.get(f'/api/entities/{name}/{key}')
            self.assertEqual(response.status_code,200,response.text)
        first=self.client.get('/api/entities/CLIENTE?page_size=10').json()
        second=self.client.get('/api/entities/CLIENTE?page_size=10&page=2').json()
        self.assertFalse({r['id_cliente'] for r in first['rows']}&{r['id_cliente'] for r in second['rows']})
        response=self.client.get('/api/entities/eventos_red?status=CRITICA&sort=fecha&desc=true')
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(all(row['severidad']=='CRITICA' for row in response.json()['rows']))
        self.assertEqual(self.client.get('/api/entities/CLIENTE',params={'q':"' OR 1=1 --"}).json()['total'],0)
        self.assertEqual(self.client.get('/api/entities/CLIENTE',params={'sort':'nombre; DELETE FROM CLIENTE'}).status_code,400)
        self.assertEqual(self.client.get('/api/entities/INVENTADO').status_code,404)
        self.assertEqual(self.client.get('/api/entities/CLIENTE?page=0').status_code,422)
        lid=self.client.get('/api/entities/LINEA').json()['rows'][0]['id_linea']
        self.assertEqual(self.client.get(f'/api/lines/{lid}/dossier').status_code,200)
    def test_crud_all_fifteen_modules(self):
        self.login(); rows,docs=fixture(); ids={}
        updates={'CLIENTE':('nombre','Cliente web editado'),'PLAN_SERVICIO':('nombre','Plan web editado'),'ESTACION_BASE':('nombre','Estación web'),'CONTRATO':('precio_pactado','65.25'),'ANTENA':('azimut',45),'EQUIPO':('fabricante','Web'),'LINEA':('estado','SUSPENDIDA'),'PAGO':('medio','EFECTIVO'),'SOLICITUD_ATENCION':('descripcion','Atención web editada'),'consumos_servicio':('cantidad',77),'mediciones_senal':('metricas.sinr_db',20),'registros_conexion':('motivo','Revisión web'),'eventos_red':('descripcion','Evento web editado'),'logs_tecnicos':('mensaje','Log web editado'),'reportes_incidencia':('diagnostico','Diagnóstico web editado')}
        for n,(name,records) in enumerate(rows.items()):
            values=dict(zip(fields(name),records[0]))
            for key in ['codigo','numero_documento','numero','iccid','numero_operacion','numero_serie']:
                if key in values: values[key]=self.tag+str(n)
            if name in ('PLAN_SERVICIO','ESTACION_BASE'): values['nombre']=values['nombre']+' '+self.tag+str(n)
            if name=='CLIENTE':
                values['numero_documento']=self.document
                values['telefono_contacto']='+51'+str(960000000+int(self.document[-7:]))
            if name=='LINEA':
                values['numero']=self.mobile
                values['iccid']='89510000000'+self.mobile
            for key,spec in fields(name).items():
                if spec.get('ref'): values[key]=ids[spec['ref'][0]]
            if name=='CONTRATO': values['estado']='SUSPENDIDO'
            if name=='LINEA': values['estado']='SUSPENDIDA'
            ids[name]=self.create(name,form(name,values))
        for name,records in docs.items():
            record=dict(records[0]); record.pop('_id')
            for key,table in [('id_linea','LINEA'),('id_antena','ANTENA'),('id_equipo','EQUIPO'),('id_estacion','ESTACION_BASE'),('id_solicitud','SOLICITUD_ATENCION')]:
                if key in record: record[key]=ids[table]
            if 'recursos' in record: record['recursos']={'id_antena':[ids['ANTENA']],'id_equipo':[ids['EQUIPO']]}
            ids[name]=self.create(name,form(name,record))
        for name,key in ids.items():
            response=self.client.get(f'/api/entities/{name}/{key}')
            self.assertEqual(response.status_code,200,response.text)
            values=form(name,response.json()); field,value=updates[name]; values[field]=value
            response=self.client.put(f'/api/entities/{name}/{key}',headers=self.conditional(name,key),json={'values':values})
            self.assertEqual(response.status_code,200,response.text)
            updated=self.client.get(f'/api/entities/{name}/{key}').json()
            if fields(name)[field]['kind']=='number': self.assertEqual(float(nested(updated,field)),float(value))
            else: self.assertEqual(str(nested(updated,field)),str(value))
        self.assertEqual(self.client.delete('/api/entities/LINEA/'+str(ids['LINEA']),headers=self.conditional('LINEA',ids['LINEA'])).status_code,400)
        while self.created:
            name,key=self.created[-1]
            response=self.client.delete(f'/api/entities/{name}/{key}',headers=self.conditional(name,key))
            self.assertEqual(response.status_code,200,response.text); self.created.pop()
            self.assertEqual(self.client.get(f'/api/entities/{name}/{key}').status_code,404)
    def test_atomic_contract_and_rollback(self):
        self.login(); rows,_=fixture()
        contract=form('CONTRATO',dict(zip(fields('CONTRATO'),rows['CONTRATO'][0])))
        line=form('LINEA',dict(zip(fields('LINEA'),rows['LINEA'][0])))
        contract['codigo']=self.tag; line.update(numero=self.mobile,iccid='89510000000'+self.mobile)
        response=self.client.post('/api/contracts',headers=self.headers,json={'contract':contract,'line':line})
        self.assertEqual(response.status_code,201,response.text)
        self.created.extend([('CONTRATO',response.json()['id']),('LINEA',response.json()['line_id'])])
        contract['codigo']=self.tag+'F'
        line['numero']=str(int(self.mobile)+1)
        response=self.client.post('/api/contracts',headers=self.headers,json={'contract':contract,'line':line})
        self.assertEqual(response.status_code,422,response.text)
        self.assertIn('iccid',response.json()['errors'])
        self.assertEqual(self.client.get('/api/entities/CONTRATO',params={'q':contract['codigo']}).json()['total'],0)
        # Incluso si una carrera concurrente omite check_unique, Oracle revierte el contrato.
        from unittest.mock import patch
        with patch.object(self.services['operator'],'check_unique',return_value=None):
            response=self.client.post('/api/contracts',headers=self.headers,json={'contract':contract,'line':line})
        self.assertEqual(response.status_code,400,response.text)
        self.assertEqual(self.client.get('/api/entities/CONTRATO',params={'q':contract['codigo']}).json()['total'],0)
    def test_validation_and_static_application(self):
        self.login()
        self.assertEqual(self.client.get('/').status_code,200)
        response=self.client.get('/api/dashboard')
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertIn("script-src 'self'",response.headers['content-security-policy'])
        self.assertEqual(self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':{'inexistente':'x'}}).status_code,422)
        response=self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':{}})
        self.assertEqual(response.status_code,422,response.text)
        self.assertNotIn('Traceback',response.text)
    def test_peruvian_validation_normalization_and_duplicates(self):
        self.login(); rows,_=fixture()
        values=form('CLIENTE',dict(zip(fields('CLIENTE'),rows['CLIENTE'][0])))
        values.update(numero_documento=self.document,nombre='Cliente prueba de formatos',correo='ana@DOMINIO.TEST',telefono_contacto='+51 (961) 000-001')
        invalid=dict(values,numero_documento='ABC',correo='ana@@dominio',telefono_contacto='123')
        response=self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':invalid})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(set(response.json()['errors']),{'numero_documento','correo','telefono_contacto'})
        key=self.create('CLIENTE',values)
        stored=self.client.get('/api/entities/CLIENTE/'+str(key)).json()
        self.assertEqual(stored['correo'],'ana@dominio.test')
        self.assertEqual(stored['telefono_contacto'],'+51961000001')
        duplicate=self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':values})
        self.assertEqual(duplicate.status_code,422,duplicate.text)
        self.assertIn('numero_documento',duplicate.json()['errors'])
        self.assertIn('telefono_contacto',duplicate.json()['errors'])
        # Teléfono repetido en otro documento se rechaza; correo libre sí se permite.
        dup_phone=dict(values,tipo_documento='RUC',numero_documento='20990009999',telefono_contacto='961000001')
        rejected_phone=self.client.post('/api/entities/CLIENTE',headers=self.headers,json={'values':dup_phone})
        self.assertEqual(rejected_phone.status_code,422,rejected_phone.text)
        self.assertEqual(set(rejected_phone.json()['errors']),{'telefono_contacto'})
        response=self.client.put('/api/entities/CLIENTE/'+str(key),headers=self.conditional('CLIENTE',key),json={'values':dict(values,fecha_registro=stored['fecha_registro'])})
        self.assertEqual(response.status_code,200,response.text)
        # Fecha de registro es asignada por el servidor al crear e inmutable al editar.
        self.assertNotEqual(stored['fecha_registro'][:10],'2026-09-01')
        tampered=dict(values,fecha_registro='2020-01-01T10:00:00Z')
        rejected_date=self.client.put('/api/entities/CLIENTE/'+str(key),headers=self.conditional('CLIENTE',key),json={'values':tampered})
        self.assertEqual(rejected_date.status_code,422,rejected_date.text)
        self.assertIn('fecha_registro',rejected_date.json()['errors'])
        values.update(tipo_documento='RUC',numero_documento='20990009999',telefono_contacto='')
        key=self.create('CLIENTE',values)
        self.assertEqual(self.client.get('/api/entities/CLIENTE/'+str(key)).json()['tipo_documento'],'RUC')
        contract=form('CONTRATO',dict(zip(fields('CONTRATO'),rows['CONTRATO'][0])))
        contract['codigo']=self.tag+'INVALID'
        line=form('LINEA',dict(zip(fields('LINEA'),rows['LINEA'][0])))
        line['numero']='not-a-phone'
        response=self.client.post('/api/contracts',headers=self.headers,json={'contract':contract,'line':line})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()['scope'],'line')
        self.assertIn('numero',response.json()['errors'])
        self.assertEqual(self.client.get('/api/entities/CONTRATO',params={'q':contract['codigo']}).json()['total'],0)
    def test_reference_search_selected_and_labels(self):
        self.login()
        response=self.client.get('/api/choices/CLIENTE',params={'q':'Quispe','limit':5})
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(all('Quispe' in text for key,text in response.json()['choices']))
        selected=self.client.get('/api/choices/CLIENTE',params={'q':'sin coincidencias','selected':1}).json()['choices']
        self.assertEqual(selected[0][0],1)
        response=self.client.get('/api/entities/CONTRATO').json()
        client=str(response['rows'][0]['id_cliente'])
        self.assertIn('Quispe',response['references']['id_cliente'][client])
        self.assertTrue(self.client.get('/api/choices/ESTACION_BASE',params={'q':'Miraflores'}).json()['choices'])
        contracts=self.client.get('/api/entities/CONTRATO',params={'q':'María Fernanda Quispe'}).json()
        rows,_=fixture()
        client_ids={row[0] for row in rows['CLIENTE'] if 'María Fernanda Quispe' in row[3]}
        expected_ids={row[0] for row in rows['CONTRATO'] if row[2] in client_ids}
        self.assertEqual(contracts['total'],len(expected_ids))
        self.assertEqual({row['id_contrato'] for row in contracts['rows']},expected_ids)
        connections=self.client.get('/api/entities/registros_conexion',params={'q':'980000001'}).json()
        self.assertEqual(connections['total'],1)
        self.assertEqual(connections['rows'][0]['id_linea'],1)
    def test_station_duplicates_ranges_and_next_code(self):
        self.login(); rows,_=fixture()
        suggestion=self.client.get('/api/entities/ESTACION_BASE/next-code')
        self.assertEqual(suggestion.status_code,200,suggestion.text)
        body=suggestion.json()
        self.assertEqual(body['field'],'codigo')
        self.assertTrue(body['value'].startswith('PE-EST-'))
        miraflores=self.client.get('/api/entities/ESTACION_BASE/next-code',params={'geo':'150122'}).json()
        self.assertTrue(miraflores['value'].startswith('PE-MIR-'))
        arequipa=self.client.get('/api/entities/ESTACION_BASE/next-code',params={'geo':'040101'}).json()
        self.assertTrue(arequipa['value'].startswith('PE-AQP-'))
        lima_dept=self.client.get('/api/entities/ESTACION_BASE/next-code',params={'geo':'15'}).json()
        self.assertTrue(lima_dept['value'].startswith('PE-LIM-'))
        ant_lim=self.client.get('/api/entities/ANTENA/next-code',params={'station':1}).json()
        self.assertTrue(ant_lim['value'].startswith('PE-ANT-LIM-'))
        eq_aqp=self.client.get('/api/entities/EQUIPO/next-code',params={'station':11}).json()
        self.assertTrue(eq_aqp['value'].startswith('PE-EQ-AQP-'))
        station=form('ESTACION_BASE',dict(zip(fields('ESTACION_BASE'),rows['ESTACION_BASE'][0])))
        station['codigo']=station['codigo'].lower()
        station['nombre']=station['nombre'].replace(' ','   ').lower()
        duplicate=self.client.post('/api/entities/ESTACION_BASE',headers=self.headers,json={'values':station})
        self.assertEqual(duplicate.status_code,422,duplicate.text)
        self.assertEqual(set(duplicate.json()['errors']),{'codigo','nombre'})
        bad_coords=dict(station,codigo=body['value'],nombre='Estación rango '+self.tag,latitud='-121211',longitud='250')
        invalid=self.client.post('/api/entities/ESTACION_BASE',headers=self.headers,json={'values':bad_coords})
        self.assertEqual(invalid.status_code,422,invalid.text)
        self.assertEqual(set(invalid.json()['errors']),{'latitud','longitud'})
        # Código interno autogenerado según ubicación si viene vacío e inmutable al editar.
        auto=dict(station,codigo='',nombre='Estación   auto  '+self.tag)
        created_id=self.create('ESTACION_BASE',auto)
        stored=self.client.get('/api/entities/ESTACION_BASE/'+str(created_id)).json()
        self.assertEqual(stored['codigo'],miraflores['value'])
        self.assertEqual(stored['nombre'],'Estación auto '+self.tag)
        altered=form('ESTACION_BASE',stored)
        altered['codigo']='PE-OTRO-999'
        rejected=self.client.put('/api/entities/ESTACION_BASE/'+str(created_id),headers=self.conditional('ESTACION_BASE',created_id),json={'values':altered})
        self.assertEqual(rejected.status_code,422,rejected.text)
        self.assertIn('codigo',rejected.json()['errors'])
        # Choices filtrados por estación devuelven solo antenas y equipos de esa estación.
        ant_st1=self.client.get('/api/choices/ANTENA',params={'station':1}).json()['choices']
        self.assertTrue(ant_st1)
        for ant_id,_ in ant_st1:
            self.assertEqual(self.client.get('/api/entities/ANTENA/'+str(ant_id)).json()['id_estacion'],1)
        eq_st1=self.client.get('/api/choices/EQUIPO',params={'station':1}).json()['choices']
        self.assertTrue(eq_st1)
        for eq_id,_ in eq_st1:
            self.assertEqual(self.client.get('/api/entities/EQUIPO/'+str(eq_id)).json()['id_estacion'],1)
        # Fecha de apertura de solicitud es asignada por el servidor e inmutable al editar.
        req=form('SOLICITUD_ATENCION',dict(zip(fields('SOLICITUD_ATENCION'),rows['SOLICITUD_ATENCION'][0])))
        req.update(codigo='',estado='ABIERTA',fecha_apertura='2020-01-01T10:00:00Z',fecha_cierre='')
        req_id=self.create('SOLICITUD_ATENCION',req)
        req_stored=self.client.get('/api/entities/SOLICITUD_ATENCION/'+str(req_id)).json()
        self.assertNotEqual(req_stored['fecha_apertura'][:10],'2020-01-01')
        req_altered=form('SOLICITUD_ATENCION',req_stored)
        req_altered['fecha_apertura']='2020-01-01T10:00:00Z'
        req_rejected=self.client.put('/api/entities/SOLICITUD_ATENCION/'+str(req_id),headers=self.conditional('SOLICITUD_ATENCION',req_id),json={'values':req_altered})
        self.assertEqual(req_rejected.status_code,422,req_rejected.text)
        self.assertIn('fecha_apertura',req_rejected.json()['errors'])

if __name__=='__main__': unittest.main()
