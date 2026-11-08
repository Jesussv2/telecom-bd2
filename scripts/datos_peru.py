"""Escenario peruano ficticio para el laboratorio. No contiene abonados reales."""
from copy import deepcopy
from datetime import timedelta

VERSION='peru-v2'

# Centros urbanos aproximados: no representan instalaciones ni cobertura reales.
# Distrito, provincia, departamento, código interno, latitud, longitud.
LOCATIONS=[
 ('Miraflores','Lima','Lima','LIM',-12.1211,-77.0297),
 ('San Isidro','Lima','Lima','LIM',-12.0989,-77.0348),
 ('Santiago de Surco','Lima','Lima','LIM',-12.1500,-76.9900),
 ('San Juan de Lurigancho','Lima','Lima','LIM',-12.0200,-77.0100),
 ('Comas','Lima','Lima','LIM',-11.9400,-77.0600),
 ('Los Olivos','Lima','Lima','LIM',-11.9700,-77.0700),
 ('La Molina','Lima','Lima','LIM',-12.0800,-76.9400),
 ('Villa El Salvador','Lima','Lima','LIM',-12.2100,-76.9400),
 ('Callao','Callao','Callao','CAL',-12.0600,-77.1400),
 ('Ventanilla','Callao','Callao','CAL',-11.8800,-77.1300),
 ('Arequipa','Arequipa','Arequipa','AQP',-16.3988,-71.5369),
 ('Cayma','Arequipa','Arequipa','AQP',-16.3800,-71.5500),
 ('Trujillo','Trujillo','La Libertad','TRU',-8.1116,-79.0288),
 ('Chiclayo','Chiclayo','Lambayeque','CHI',-6.7714,-79.8409),
 ('Piura','Piura','Piura','PIU',-5.1945,-80.6328),
 ('Sullana','Sullana','Piura','SUL',-4.9039,-80.6853),
 ('Cusco','Cusco','Cusco','CUS',-13.5171,-71.9785),
 ('Wanchaq','Cusco','Cusco','CUS',-13.5300,-71.9600),
 ('Huancayo','Huancayo','Junín','HYO',-12.0651,-75.2049),
 ('Iquitos','Maynas','Loreto','IQT',-3.7491,-73.2538),
 ('Tacna','Tacna','Tacna','TAC',-18.0146,-70.2536),
 ('Puno','Puno','Puno','PUN',-15.8402,-70.0219),
 ('Juliaca','San Román','Puno','JUL',-15.4997,-70.1333),
 ('Callería','Coronel Portillo','Ucayali','PUC',-8.3791,-74.5539),
 ('Tarapoto','San Martín','San Martín','TAR',-6.4825,-76.3727),
 ('Cajamarca','Cajamarca','Cajamarca','CAJ',-7.1617,-78.5128),
 ('Huánuco','Huánuco','Huánuco','HCO',-9.9306,-76.2422),
 ('Ica','Ica','Ica','ICA',-14.0678,-75.7286),
 ('Chimbote','Santa','Áncash','CHM',-9.0745,-78.5936),
 ('Huaraz','Huaraz','Áncash','HUA',-9.5278,-77.5278),
]
PEOPLE=[
 'María Fernanda Quispe Huamán','José Luis Flores Rojas','Rosa Elena Mamani Condori',
 'Carlos Alberto Sánchez Torres','Ana Lucía García Mendoza','Luis Enrique Ramos Pérez',
 'Carmen Isabel Chávez Salazar','Jorge Antonio Huamán Castro','Lucía Valeria Paredes Díaz',
 'Miguel Ángel Cárdenas Soto','Patricia Milagros Aguilar León','Pedro Manuel Vásquez Peña',
 'Diana Carolina Fernández Ruiz','Víctor Raúl Gonzales Medina','Gabriela Alejandra Ríos Vargas',
 'Renato Alonso Palomino Cruz','Claudia Beatriz Mendoza Ponce','Fernando Javier Espinoza Silva',
 'Andrea Soledad Cueva Morales','Ricardo Martín Salas Núñez','Paola Estefanía Gutiérrez Campos',
 'Diego Sebastián Acosta Valdivia','Verónica Elizabeth Castillo Vega','Óscar Daniel Hidalgo Tapia',
 'Fiorella Cristina Alvarado Cáceres','Hugo Ernesto Carrasco Quiroz','Natalia Fernanda Arias Velarde',
 'Eduardo Felipe Tello Zambrano','Silvia Maribel Valverde Lozano','Álvaro Gabriel Navarro Chacón',
]
BUSINESSES=['Servicios Andinos Demo S.A.C.','Comercial Pacífico Demo E.I.R.L.',
 'Inversiones Misti Demo S.A.C.','Logística Amazónica Demo S.R.L.','Soluciones Valle Demo S.A.C.']
TECHNICIANS=['Técnica Demo Rosa Huamán','Técnico Demo José Mamani','Técnica Demo Ana Flores',
 'Técnico Demo Carlos Quispe','Técnica Demo Lucía Ramos']

def contextualize(rows,docs,local_hours=True):
    rows,docs=deepcopy(rows),deepcopy(docs)
    for index,location in enumerate(LOCATIONS):
        i=index+1
        district,province,department,code,lat,lon=location
        place=f'{district}, {province}, {department}'
        client=rows['CLIENTE'][index]
        if i%6==0:
            client[1:4]=['RUC',f'209900{i:05d}',BUSINESSES[i//6-1]]
        else:
            client[1:4]=['DNI',f'{72000000+i:08d}',PEOPLE[index]+' [DEMO]']
        client[4]=f'cliente.pe.{i:02d}@example.test'
        client[5]=f'+5197000{i:04d}'
        # Ocho dígitos y once dígitos son formatos de muestra, no documentos verificados.
        tier=index%6
        price=[29.90,39.90,49.90,59.90,69.90,89.90][tier]
        gb=[10,20,30,50,75,100][tier]
        segment=['Personal','Estudiante','Emprendedor','Trabajo','Negocio'][index//6]
        plan=rows['PLAN_SERVICIO'][index]
        plan[1:7]=[f'PE-POST-{i:03d}',f'Perú Conecta {segment} {gb} GB',price,gb*1000,300*(tier+1),100*(tier+1)]
        station=rows['ESTACION_BASE'][index]
        station[1:7]=[f'PE-{code}-{i:03d}',f'EB Demo {district}',district,
            f'Punto de prueba {i:02d}, {place}',lat,lon]
        contract=rows['CONTRATO'][index]
        contract[1]=f'PE-CT-2026-{i:04d}'; contract[6]=price
        antenna=rows['ANTENA'][index]
        antenna[2]=f'PE-ANT-{code}-{i:03d}'
        equipment=rows['EQUIPO'][index]
        equipment[2]=f'PE-DEMO-{code}-{i:04d}'
        equipment[4]='Telecom Académica Perú'
        equipment[5]=f'Demo-{equipment[3]}-{i:02d}'
        line=rows['LINEA'][index]
        line[2]=f'98000{i:04d}'
        payment=rows['PAGO'][index]
        payment[2]=f'PE-DEMO-OP-{i:06d}'; payment[5]=price
        request=rows['SOLICITUD_ATENCION'][index]
        request[1]=f'PE-AT-2026-{i:04d}'
        descriptions={
          'SEÑAL':f'Señal débil reportada durante el recorrido de prueba en {district}.',
          'CONEXION':f'Interrupción de datos móviles en la prueba de conexión de {district}.',
          'CONSUMO':f'Consulta sobre el consumo del paquete pospago en {district}.',
          'PAGO':f'Validación del pago mensual en soles del servicio probado en {district}.',
          'OTRO':f'Actualización de datos de contacto del cliente de demostración en {district}.',
        }
        request[4]=descriptions[request[3]]+' Escenario ficticio de laboratorio.'
        # Los timestamps existentes son UTC y la interfaz los presenta en Lima.
        for name in docs:
            doc=docs[name][index]
            if name=='consumos_servicio':
                doc['origen']='SIMULADOR_PE'
                doc['detalle']={'lote':VERSION,'pais':'PE','distrito':district,'provincia':province,
                    'departamento':department,'simulado':True}
            elif name=='mediciones_senal':
                doc['ubicacion']={'latitud':lat,'longitud':lon}
            elif name=='registros_conexion':
                doc['motivo']=(f'Interrupción simulada durante recorrido en {district}' if doc['resultado']=='FALLIDA'
                    else f'Conexión de demostración en {district}')
            elif name=='eventos_red':
                doc['descripcion']=f"{doc['tipo'].replace('_',' ').capitalize()} en EB Demo {district} ({department})."
                doc['detalle']={'pais':'PE','departamento':department,'provincia':province,'distrito':district,
                    'causa':'Prueba controlada de operación y mantenimiento','duracion_minutos':i,'simulado':True}
            elif name=='logs_tecnicos':
                doc['componente']=f'supervisor-{code.lower()}'
                doc['mensaje']=f"Diagnóstico de laboratorio del equipo {equipment[2]} en {district}."
                doc['contexto']={'pais':'PE','zona_horaria':'America/Lima','departamento':department,
                    'distrito':district,'secuencia':i,'simulado':True}
                doc['correlacion']=f'PE-AT-2026-{i:04d}'
            elif name=='reportes_incidencia':
                doc['diagnostico']=f'Revisión de la atención por {request[3].lower()} en {district}, {department}. Caso de demostración.'
                doc['acciones']=[{'fecha':doc['fecha'],'descripcion':f'Verificación de la línea {line[2]} y de sus registros de conexión.',
                    'autor':TECHNICIANS[index%len(TECHNICIANS)]}]
        if local_hours:
            # Horarios de atención de Lima, almacenados como UTC (09:00 = 14:00 UTC).
            client[6]+=timedelta(hours=14)
            line[4]+=timedelta(hours=14)
            payment[3]+=timedelta(hours=15)
            request[7]+=timedelta(hours=14)
            if request[8] is not None: request[8]+=timedelta(hours=14)
            for name in docs:
                document=docs[name][index]
                for key in ['fecha','inicio','fin']:
                    if key in document: document[key]+=timedelta(hours=14)
                for action in document.get('acciones',[]): action['fecha']+=timedelta(hours=14)
    return rows,docs
