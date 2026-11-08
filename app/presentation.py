"""Presentación orientada a las tareas del operador."""
from app.metadata import DISPLAY

DISPLAY.update({'_id':'Identificador','tipo_documento':'Tipo de documento','numero_documento':'Documento','telefono_contacto':'Teléfono de contacto','fecha_registro':'Fecha de registro','fecha_activacion':'Activación','fecha_inicio':'Inicio','fecha_fin':'Fin','fecha_pago':'Fecha del pago','numero_operacion':'N.º de operación','numero_serie':'N.º de serie','fecha_instalacion':'Instalación','fecha_apertura':'Apertura','fecha_cierre':'Cierre','descripcion':'Descripción','codigo':'Código','numero':'Número de línea','tecnologia':'Tecnología','diagnostico':'Diagnóstico','correlacion':'Correlación','metricas.rsrp_dbm':'RSRP (dBm)','metricas.rsrq_db':'RSRQ (dB)','metricas.sinr_db':'SINR (dB)','ubicacion.latitud':'Latitud','ubicacion.longitud':'Longitud','recursos.id_antena':'Antenas relacionadas','recursos.id_equipo':'Equipos relacionados','ip_asignada':'IP asignada','acciones':'Acciones realizadas','evidencias':'Archivos de evidencia'})
COLUMNS={
 'CLIENTE':['numero_documento','nombre','correo','estado'],
 'PLAN_SERVICIO':['codigo','nombre','cargo_mensual','datos_mb','estado'],
 'CONTRATO':['codigo','id_cliente','id_plan','precio_pactado','estado'],
 'LINEA':['numero','id_contrato','fecha_activacion','estado'],
 'PAGO':['numero_operacion','id_contrato','periodo','monto','estado'],
 'SOLICITUD_ATENCION':['codigo','id_linea','categoria','prioridad','estado'],
 'ESTACION_BASE':['codigo','nombre','distrito','estado'],
 'ANTENA':['codigo','id_estacion','tecnologia','banda_mhz','estado'],
 'EQUIPO':['numero_serie','id_estacion','tipo','modelo','estado'],
 'consumos_servicio':['id_linea','fecha','servicio','cantidad','unidad'],
 'mediciones_senal':['id_antena','fecha','tecnologia','metricas.rsrp_dbm','metricas.sinr_db'],
 'registros_conexion':['id_linea','id_antena','inicio','resultado'],
 'eventos_red':['fecha','id_estacion','tipo','severidad','descripcion'],
 'logs_tecnicos':['fecha','id_equipo','nivel','mensaje'],
 'reportes_incidencia':['id_solicitud','fecha','diagnostico'],
}
SINGULAR={'CLIENTE':'cliente','PLAN_SERVICIO':'plan','CONTRATO':'contrato','LINEA':'línea','PAGO':'pago','SOLICITUD_ATENCION':'solicitud','ESTACION_BASE':'estación','ANTENA':'antena','EQUIPO':'equipo','consumos_servicio':'consumo','mediciones_senal':'medición','registros_conexion':'conexión','eventos_red':'evento','logs_tecnicos':'log','reportes_incidencia':'informe'}
SECTIONS={
 'CLIENTE':[('Identificación',['tipo_documento','numero_documento','nombre']),('Contacto',['correo','telefono_contacto']),('Registro',['estado','fecha_registro'])],
 'CONTRATO':[('Titular y servicio',['id_cliente','id_plan']),('Condiciones',['codigo','precio_pactado','fecha_inicio','fecha_fin','estado'])],
 'SOLICITUD_ATENCION':[('Solicitud',['codigo','id_linea','categoria','prioridad']),('Seguimiento',['descripcion','estado','fecha_apertura','fecha_cierre'])],
 'reportes_incidencia':[('Informe técnico',['id_solicitud','fecha','diagnostico']),('Intervención',['acciones','evidencias']),('Recursos relacionados',['recursos.id_antena','recursos.id_equipo'])],
}
HELP={'CLIENTE':'Identificación y contacto de tus clientes.','CONTRATO':'Condiciones comerciales y líneas asociadas.','LINEA':'Números, contratos y estado del servicio.','PAGO':'Pagos registrados y anulaciones por contrato.','SOLICITUD_ATENCION':'Seguimiento de solicitudes.','reportes_incidencia':'Diagnósticos, intervenciones y evidencias de atención.'}
BG='#f4f7fb'; NAVY='#101f34'; ACCENT='#215ed8'; INK='#172b46'; MUTED='#64758c'; BORDER='#dce4ef'; WHITE='#ffffff'; SUCCESS='#11744e'; DANGER='#b33440'
def human(value):
    return str(value).replace('_',' ').capitalize() if value is not None else '—'
def creation_title(name):
    feminine=name in ('LINEA','SOLICITUD_ATENCION','ESTACION_BASE','ANTENA','mediciones_senal','registros_conexion')
    return ('Nueva ' if feminine else 'Nuevo ')+SINGULAR[name]
def identity(name,record):
    from app.metadata import fields
    return record[next(iter(fields(name)))] if name.isupper() else record['_id']
def record_title(name,record):
    return str(next((record.get(k) for k in ['nombre','codigo','numero_operacion','numero_serie','numero','diagnostico','descripcion','mensaje'] if record.get(k)),identity(name,record)))[:90]
def filter_field(name):
    from app.metadata import fields
    return next((f for f in ['estado','severidad','resultado','nivel','servicio'] if f in fields(name)),None)
