import unittest
import copy
from web_api.validation import normalize_phone,normalize_email,validate_form,FormValidationError
from app.metadata import fields
from scripts.modelo_telecom import fixture

class FormatTests(unittest.TestCase):
    def client(self):
        rows,_=fixture(); return dict(zip(fields('CLIENTE'),rows['CLIENTE'][0]))
    def test_phone_canonicalization_and_rejection(self):
        for value in ['970000001','+51 970 000 001','0051 (970) 000-001','51970000001']:
            self.assertEqual(normalize_phone(value),'970000001')
            self.assertEqual(normalize_phone(value,True),'+51970000001')
        for value in ['97000000','870000001','+52 970000001','9abcdefgh','970000001 ext.2','٩٧٠٠٠٠٠٠١']:
            with self.subTest(value=value),self.assertRaises(ValueError): normalize_phone(value)
    def test_documents_preserve_zeroes_and_require_exact_length(self):
        for kind,value in [('DNI','00123456'),('CE','001234567'),('RUC','20990000006')]:
            values=dict(self.client(),tipo_documento=kind,numero_documento=value)
            self.assertEqual(validate_form('CLIENTE',values)['numero_documento'],value)
            with self.assertRaises(FormValidationError) as error: validate_form('CLIENTE',dict(values,numero_documento=value+'0'))
            self.assertIn('numero_documento',error.exception.errors)
    def test_email_and_optional_contacts(self):
        self.assertEqual(normalize_email('Ana+ventas@EMPRESA.PE'),'Ana+ventas@empresa.pe')
        for value in ['ana','ana@@empresa.pe','a..b@empresa.pe','ana@-empresa.pe','ana@empresa',' ana@empresa.pe','ana@empresa..pe']:
            with self.subTest(value=value),self.assertRaises(ValueError): normalize_email(value)
        values=validate_form('CLIENTE',dict(self.client(),correo='',telefono_contacto=''))
        self.assertEqual(values['correo'],'')
        self.assertEqual(values['telefono_contacto'],'')

    def test_oracle_numeric_ranges_and_1438_message(self):
        import oracledb
        from app.service import user_message
        rows,_=fixture()
        station=dict(zip(fields('ESTACION_BASE'),rows['ESTACION_BASE'][0]))
        with self.assertRaises(FormValidationError) as error:
            validate_form('ESTACION_BASE',dict(station,latitud='-121211',longitud='181'))
        self.assertEqual(set(error.exception.errors),{'latitud','longitud'})
        antenna=dict(zip(fields('ANTENA'),rows['ANTENA'][0]))
        with self.assertRaises(FormValidationError) as error:
            validate_form('ANTENA',dict(antenna,azimut='360',banda_mhz='0'))
        self.assertEqual(set(error.exception.errors),{'azimut','banda_mhz'})
        plan=dict(zip(fields('PLAN_SERVICIO'),rows['PLAN_SERVICIO'][0]))
        with self.assertRaises(FormValidationError) as error:
            validate_form('PLAN_SERVICIO',dict(plan,cargo_mensual='100000000'))
        self.assertIn('cargo_mensual',error.exception.errors)
        class FakeOracleError(oracledb.Error): pass
        err=FakeOracleError(type('Obj',(),{'code':1438})())
        self.assertIn('rango',user_message(err))
        self.assertEqual(validate_form('ESTACION_BASE',dict(station,nombre='  EB   Miraflores  '))['nombre'],'EB Miraflores')

    def test_cross_field_rules_across_oracle_and_mongo(self):
        rows,docs=fixture()
        pago=dict(zip(fields('PAGO'),rows['PAGO'][0]))
        self.assertEqual(validate_form('PAGO',dict(pago,periodo='2026-11'))['periodo'],'2026-11')
        for bad in ('11/2026','2026-13','2026-00'):
            with self.subTest(periodo=bad),self.assertRaises(FormValidationError) as error:
                validate_form('PAGO',dict(pago,periodo=bad))
            self.assertIn('periodo',error.exception.errors)
        contrato=dict(zip(fields('CONTRATO'),rows['CONTRATO'][0]))
        with self.assertRaises(FormValidationError) as error:
            validate_form('CONTRATO',dict(contrato,fecha_inicio='2026-10-10',fecha_fin='2026-10-09'))
        self.assertIn('fecha_fin',error.exception.errors)
        solicitud=dict(zip(fields('SOLICITUD_ATENCION'),rows['SOLICITUD_ATENCION'][0]))
        with self.assertRaises(FormValidationError) as error:
            validate_form('SOLICITUD_ATENCION',dict(solicitud,estado='CERRADA',fecha_cierre=''))
        self.assertIn('fecha_cierre',error.exception.errors)
        with self.assertRaises(FormValidationError) as error:
            validate_form('SOLICITUD_ATENCION',dict(solicitud,estado='ABIERTA',fecha_apertura='2026-10-02T14:00:00Z',fecha_cierre='2026-10-03T14:00:00Z'))
        self.assertIn('fecha_cierre',error.exception.errors)
        with self.assertRaises(FormValidationError) as error:
            validate_form('SOLICITUD_ATENCION',dict(solicitud,estado='CERRADA',fecha_apertura='2026-10-05T14:00:00Z',fecha_cierre='2026-10-02T14:00:00Z'))
        self.assertIn('fecha_cierre',error.exception.errors)
        consumo=dict(docs['consumos_servicio'][0])
        with self.assertRaises(FormValidationError) as error:
            validate_form('consumos_servicio',dict(consumo,servicio='VOZ',unidad='MB'))
        self.assertIn('unidad',error.exception.errors)
        conexion=dict(docs['registros_conexion'][0])
        with self.assertRaises(FormValidationError) as error:
            validate_form('registros_conexion',dict(conexion,inicio='2026-10-02T15:00:00Z',fin='2026-10-02T14:00:00Z',resultado='FALLIDA',motivo=''))
        self.assertEqual(set(error.exception.errors),{'fin','motivo'})
        evento=dict(docs['eventos_red'][0])
        with self.assertRaises(FormValidationError) as error:
            validate_form('eventos_red',dict(evento,tipo='FALLO_ANTENA',id_antena=''))
        self.assertIn('id_antena',error.exception.errors)

    def test_iccid_and_ip_formats(self):
        rows,docs=fixture()
        linea=dict(zip(fields('LINEA'),rows['LINEA'][0]))
        self.assertEqual(validate_form('LINEA',dict(linea,iccid='8951 0100-0000-0000-001'))['iccid'],'8951010000000000001')
        self.assertEqual(validate_form('LINEA',dict(linea,iccid='89510100000000000012'))['iccid'],'89510100000000000012')
        for bad in ('ABC-123','895101000000000000','895101000000000000123'):
            with self.subTest(iccid=bad),self.assertRaises(FormValidationError) as error:
                validate_form('LINEA',dict(linea,iccid=bad))
            self.assertIn('iccid',error.exception.errors)
        conexion=dict(docs['registros_conexion'][0])
        for ok in ('','10.42.1.15','2001:db8::1'):
            self.assertEqual(validate_form('registros_conexion',dict(conexion,ip_asignada=ok))['ip_asignada'],ok)
        for bad in ('hola','999.1.1.1','10.0.0'):
            with self.subTest(ip=bad),self.assertRaises(FormValidationError) as error:
                validate_form('registros_conexion',dict(conexion,ip_asignada=bad))
            self.assertIn('ip_asignada',error.exception.errors)


class NestedValidationTests(unittest.TestCase):
    def incident(self):
        from app.serialization import json_safe
        from tests_web.test_api import form
        _,docs=fixture()
        return form('reportes_incidencia',json_safe(docs['reportes_incidencia'][0]))

    def errors(self,values):
        with self.assertRaises(FormValidationError) as error:
            validate_form('reportes_incidencia',values)
        return error.exception.errors

    def test_incomplete_action_and_evidence_report_exact_paths(self):
        values=self.incident();values['acciones']=[{'fecha':'2026-02-30T10:00','descripcion':'  ','autor':''}]
        values['evidencias']=[{'nombre':'Imagen de antena','ruta':'','tipo':''}]
        self.assertEqual(set(self.errors(values)),{'acciones.0.fecha','acciones.0.descripcion','acciones.0.autor','evidencias.0.ruta','evidencias.0.tipo'})

    def test_arrays_and_objects_are_typed_before_database_write(self):
        for path,value in [('acciones',{}),('evidencias','null'),('recursos.id_antena',[1,'2']),('recursos.id_equipo',[True])]:
            with self.subTest(path=path):
                errors=self.errors(dict(self.incident(),**{path:value}))
                self.assertTrue(any(key==path or key.startswith(path+'.') for key in errors))

    def test_nested_identifier_bounds_and_empty_lists(self):
        values=self.incident();values.update(acciones=[],evidencias=[])
        self.assertEqual(validate_form('reportes_incidencia',values)['acciones'],[])
        errors=self.errors(dict(values,**{'recursos.id_antena':[1,0,10000000000]}))
        self.assertEqual(set(errors),{'recursos.id_antena.1','recursos.id_antena.2'})

    def test_known_fields_validate_without_removing_extra_metadata(self):
        values=self.incident();values['acciones'][0]['metadatos']={'ticket':'EXTRA','numero':{'$numberDecimal':'0.1234567890123456789012345678901234'}}
        before=copy.deepcopy(values)
        self.assertEqual(validate_form('reportes_incidencia',values),before)
        self.assertEqual(values,before)

    def test_invalid_json_and_wrong_item_shape_are_localized(self):
        self.assertIn('acciones',self.errors(dict(self.incident(),acciones='[incompleto')))
        self.assertIn('acciones.0',self.errors(dict(self.incident(),acciones=[3])))

    def test_partial_optional_group_requires_its_other_coordinates(self):
        from tests_web.test_api import form
        _,docs=fixture();values=form('mediciones_senal',docs['mediciones_senal'][0])
        values.update({'ubicacion.latitud':-12,'ubicacion.longitud':''})
        with self.assertRaises(FormValidationError) as error:validate_form('mediciones_senal',values)
        self.assertIn('ubicacion.longitud',error.exception.errors)
