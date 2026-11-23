from app.database import BUSINESS_SCHEMA as SCHEMA
import json
import os
import unittest
import uuid
from unittest.mock import patch
import oracledb
from app.service import Service, BusinessError
from app.metadata import fields
from app.formatting import nested, json_default
from app.numbers import decimal_value

def form(name,record):
    result={}
    for path,spec in fields(name).items():
        value=nested(record,path)
        if value is None: value=''
        if spec['kind']=='json' and not isinstance(value,str): value=json.dumps(value,default=json_default)
        result[path]=value
    return result

from tests_support.safety import require_isolated
from tests_support.data import fixture
from tests_support.lifecycle import prepare_line_removal

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        require_isolated()
        self.service=Service(readonly=False); self.oracle_records=[]; self.mongo_records=[]
        self.tag='T'+uuid.uuid4().hex[:10]
    def tearDown(self):
        try:
            for name,key in reversed(self.mongo_records): self.service.delete(name,key)
            for name,key in reversed(self.oracle_records):
                if name=='LINEA': prepare_line_removal(self.service,key)
                self.service.delete(name,key)
        finally: self.service.close()
    def create(self,name,values):
        key=self.service.save(name,values); self.oracle_records.append((name,key)); return key
    def test_crud_all_tables_and_collections(self):
        rows,docs=fixture(); ids={}; data_by_table={}
        for n,(name,rows_) in enumerate(rows.items()):
            values=dict(zip(fields(name),rows_[0]))
            for key in ['codigo','numero_documento','numero','iccid','numero_operacion','numero_serie']:
                if key in values: values[key]=self.tag+str(n)
            if name in ('PLAN_SERVICIO','ESTACION_BASE'): values['nombre']=values['nombre']+' '+self.tag+str(n)
            if name=='CLIENTE': values['telefono_contacto']='+519'+str(81000000+uuid.uuid4().int%1000000)
            for key,spec in fields(name).items():
                if spec.get('ref'): values[key]=ids[spec['ref'][0]]
            if name=='CONTRATO': values['estado']='SUSPENDIDO'
            if name=='LINEA': values['estado']='SUSPENDIDA'
            key=self.create(name,form(name,values)); ids[name]=key
            pk=next(iter(fields(name)))
            actual=next(r for r in self.service.list(name,str(key)) if r[pk]==key)
            updates={'CLIENTE':('nombre','Cliente prueba editado'),'PLAN_SERVICIO':('nombre','Plan prueba editado'),'ESTACION_BASE':('nombre','Estación editada'),'CONTRATO':('precio_pactado','65.25'),'ANTENA':('azimut','45'),'EQUIPO':('fabricante','Prueba'),'LINEA':('estado','SUSPENDIDA'),'PAGO':('medio','EFECTIVO'),'SOLICITUD_ATENCION':('descripcion','Atención editada')}
            field,value=updates[name]; actual[field]=value
            self.service.save(name,form(name,actual),key)
            updated=next(r for r in self.service.list(name,str(key)) if r[pk]==key)
            if fields(name)[field]['kind']=='number': self.assertEqual(float(updated[field]),float(value))
            else: self.assertEqual(str(updated[field]),str(value))
            data_by_table[name]=updated
        for name,documents in docs.items():
            doc=dict(documents[0]); doc.pop('_id')
            for key,table in [('id_linea','LINEA'),('id_antena','ANTENA'),('id_equipo','EQUIPO'),('id_estacion','ESTACION_BASE'),('id_solicitud','SOLICITUD_ATENCION')]:
                if key in doc: doc[key]=ids[table]
            if 'recursos' in doc: doc['recursos']={'id_antena':[ids['ANTENA']],'id_equipo':[ids['EQUIPO']]}
            key=self.service.save(name,form(name,doc)); self.mongo_records.append((name,key))
            self.assertEqual(self.service.db[name].count_documents({'_id':key}),1)
            updates={'consumos_servicio':('cantidad',77),'mediciones_senal':('metricas.sinr_db',20),'registros_conexion':('motivo','Revisión'),'eventos_red':('descripcion','Evento editado'),'logs_tecnicos':('mensaje','Log editado'),'reportes_incidencia':('diagnostico','Diagnóstico editado')}
            values=form(name,self.service.db[name].find_one({'_id':key})); field,value=updates[name]; values[field]=value
            self.service.save(name,values,key)
            actual=nested(self.service.db[name].find_one({'_id':key}),field)
            self.assertEqual(decimal_value(actual),decimal_value(value)) if isinstance(value,(int,float)) else self.assertEqual(actual,value)
        with self.assertRaises(BusinessError): self.service.delete('LINEA',ids['LINEA'])
        with self.assertRaises(BusinessError): self.service.save('eventos_red',dict(form('eventos_red',docs['eventos_red'][0]),id_antena=999999))
        dossier=self.service.dossier(ids['LINEA'])
        self.assertEqual(len(dossier['informes']),1)
        self.assertEqual(len(dossier['conexiones']),1)
        # El borrado se prueba y verifica en orden inverso a las dependencias.
        while self.mongo_records:
            name,key=self.mongo_records[-1]; self.service.delete(name,key); self.mongo_records.pop()
            self.assertIsNone(self.service.db[name].find_one({'_id':key}))
        while self.oracle_records:
            name,key=self.oracle_records[-1]
            if name=='LINEA': prepare_line_removal(self.service,key)
            self.service.delete(name,key); self.oracle_records.pop()
            pk=next(iter(fields(name)))
            self.assertFalse(any(r[pk]==key for r in self.service.list(name,str(key))))
    def test_contract_atomicity_and_missing_reference(self):
        rows,_=fixture()
        contract=dict(zip(fields('CONTRATO'),rows['CONTRATO'][0])); contract['codigo']=self.tag
        line=dict(zip(fields('LINEA'),rows['LINEA'][0])); line.update(numero=self.tag,iccid=self.tag)
        cid,lid=self.service.new_contract(form('CONTRATO',contract),form('LINEA',line))
        self.oracle_records.extend([('CONTRATO',cid),('LINEA',lid)])
        contract['codigo']=self.tag+'F'
        # La línea duplicada debe revertir también el contrato insertado.
        with self.assertRaises(oracledb.Error): self.service.new_contract(form('CONTRATO',contract),form('LINEA',line))
        self.assertFalse(self.service.list('CONTRATO',self.tag+'F'))
        contract['id_cliente']=999999
        with self.assertRaises(BusinessError): self.service.new_contract(form('CONTRATO',contract),form('LINEA',line))
    def test_readonly_permissions_and_sql_injection_literal(self):
        self.assertFalse(self.service.list('CLIENTE',"' OR 1=1 --"))
        with patch.dict(os.environ,{'ORACLE_USER':os.environ['BD2_ORACLE_READER_USER'],'ORACLE_PASSWORD':os.environ['BD2_ORACLE_READER_PASSWORD'],'MONGO_USER':os.environ['BD2_MONGO_READER_USER'],'MONGO_PASSWORD':os.environ['BD2_MONGO_READER_PASSWORD']}):
            reader=Service(readonly=True)
        try:
            self.assertTrue(reader.list('CLIENTE')); self.assertTrue(reader.list('logs_tecnicos'))
            with self.assertRaises(PermissionError): reader.delete('CLIENTE',1)
            with reader.oracle() as conn,conn.cursor() as cur:
                with self.assertRaises(oracledb.Error) as err: cur.execute(f'UPDATE {SCHEMA}.CLIENTE SET nombre=nombre WHERE id_cliente=1')
                self.assertIn(err.exception.args[0].code,(1031,41900))
            from pymongo.errors import OperationFailure
            with self.assertRaises(OperationFailure) as err: reader.db.logs_tecnicos.delete_one({'_id':None})
            self.assertEqual(err.exception.code,13)
        finally: reader.close()
    def test_server_paging_filters_and_order(self):
        total=self.service.count('CLIENTE')
        pages=[self.service.list('CLIENTE',limit=25,offset=offset,sort='id_cliente') for offset in range(0,total,25)]
        ids=[row['id_cliente'] for page in pages for row in page]
        self.assertEqual(len(ids),total)
        self.assertEqual(len(set(ids)),total)
        self.assertEqual(ids,sorted(ids))
        self.assertEqual(self.service.list('CLIENTE',limit=25,offset=total),[])
        for name,field,value,sort in [('SOLICITUD_ATENCION','estado','ABIERTA','fecha_apertura'),('eventos_red','severidad','CRITICA','fecha')]:
            status=(field,value); total=self.service.count(name,status=status)
            rows=self.service.list(name,limit=100,status=status,sort=sort,descending=True)
            self.assertEqual(len(rows),total)
            self.assertTrue(all(r[field]==value for r in rows))
            self.assertEqual([r[sort] for r in rows],sorted((r[sort] for r in rows),reverse=True))
        with self.assertRaises(BusinessError): self.service.list('CLIENTE',sort='nombre; DELETE FROM CLIENTE')

    def test_paging_empty_small_and_multiple_page_boundaries(self):
        rows,_=fixture()
        base=dict(zip(fields('CLIENTE'),rows['CLIENTE'][0]))
        created=[]
        number=81000000+uuid.uuid4().int%1000000
        for size in [0,1,24,25,26,60,61]:
            while len(created)<size:
                values=dict(base,nombre=self.tag+' volumen '+str(len(created)),numero_documento=str(number+len(created)),telefono_contacto='')
                created.append(self.create('CLIENTE',form('CLIENTE',values)))
            self.assertEqual(self.service.count('CLIENTE',self.tag),size)
            actual=[]
            for offset in range(0,size+25,25):
                page=self.service.list('CLIENTE',self.tag,limit=25,offset=offset,sort='id_cliente')
                self.assertLessEqual(len(page),25)
                actual.extend(row['id_cliente'] for row in page)
            self.assertEqual(actual,sorted(created))

if __name__=='__main__': unittest.main()
