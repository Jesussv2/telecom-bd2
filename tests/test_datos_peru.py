"""Coherencia del escenario peruano y protección de las ediciones durante la migración."""
import unittest
from copy import deepcopy
from datetime import timedelta,timezone
from scripts.datos_peru import LOCATIONS
from scripts.modelo_telecom import fixture
from scripts.adaptar_datos_peru import dataset,build_plan

class PeruDataTests(unittest.TestCase):
    def test_formats_geography_prices_and_preserved_references(self):
        rows,docs=fixture()
        self.assertTrue(all(len(records)==30 for records in [*rows.values(),*docs.values()]))
        self.assertEqual(len({p[1] for p in rows['PLAN_SERVICIO']}),30)
        self.assertEqual(len({p[2] for p in rows['PLAN_SERVICIO']}),30)
        for i,client in enumerate(rows['CLIENTE']):
            self.assertRegex(client[2],r'^\d{8}$' if client[1]=='DNI' else r'^20\d{9}$')
            self.assertRegex(client[5],r'^\+519\d{8}$')
            self.assertTrue(client[4].endswith('@example.test'))
            self.assertRegex(rows['LINEA'][i][2],r'^9\d{8}$')
            self.assertEqual(rows['CONTRATO'][i][6],rows['PLAN_SERVICIO'][i][3])
            self.assertEqual(rows['PAGO'][i][5],rows['CONTRATO'][i][6])
            activation=rows['LINEA'][i][4].replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=-5)))
            self.assertGreaterEqual(activation.date(),rows['CONTRATO'][i][4].date())
            self.assertEqual(activation.hour,9)
            self.assertEqual(rows['ESTACION_BASE'][i][3],LOCATIONS[i][0])
            self.assertEqual(docs['mediciones_senal'][i]['ubicacion'],{'latitud':LOCATIONS[i][4],'longitud':LOCATIONS[i][5]})
            self.assertEqual(docs['eventos_red'][i]['id_estacion'],rows['ESTACION_BASE'][i][0])
            self.assertEqual(docs['reportes_incidencia'][i]['id_solicitud'],rows['SOLICITUD_ATENCION'][i][0])
    def test_migration_preserves_user_edits_and_is_idempotent(self):
        old,new=dataset(); current=deepcopy(old)
        current['CLIENTE'][0]['nombre']='Edición del usuario'
        current['logs_tecnicos'][0]['mensaje']='Log editado por el usuario'
        current['CLIENTE'].append({**old['CLIENTE'][0],'id_cliente':9000,'numero_documento':'90000000'})
        actions,status=build_plan(current,old,new)
        self.assertEqual(status['CLIENTE']['editados_conservados'],1)
        self.assertEqual(status['CLIENTE']['ajenos_conservados'],1)
        self.assertEqual(status['logs_tecnicos']['editados_conservados'],1)
        self.assertFalse(any(name=='CLIENTE' and before[pk] in (1,9000) for name,pk,before,after in actions))
        self.assertEqual(len(actions),448)
        actions,status=build_plan(new,old,new)
        self.assertEqual(actions,[])
        self.assertTrue(all(counts['ya_adaptados']==30 for counts in status.values()))
