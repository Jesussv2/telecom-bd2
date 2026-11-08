"""Genera informe y modelos desde el esquema implementado y las evidencias locales."""
import json, re, html, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/entrega'; FIG=OUT/'diagramas'; FIG.mkdir(parents=True,exist_ok=True)
D=json.loads((Path(__file__).with_name('datos_modelo.json')).read_text(encoding='utf-8'))
NAVY='#13354b'; TEAL='#087f7a'; GRAY='#516675'
FONT='C:/Windows/Fonts/arial.ttf'; BOLD='C:/Windows/Fonts/arialbd.ttf'
SOURCES=[
 ('S1','OSIPTEL','Líneas móviles al cierre de 2025','27 febrero 2026','https://www.osiptel.gob.pe/portal-del-usuario/noticias/osiptel-cu%C3%A1ntas-l%C3%ADneas-m%C3%B3viles-hay-en-per%C3%BA-al-cierre-de-2025/'),
 ('S2','OSIPTEL','Checa tu señal','información reportada al segundo trimestre de 2026','https://checatusenal.osiptel.gob.pe/'),
 ('S3','ETSI y 3GPP','TS 138 401 V17.5.0 NG RAN Architecture description','julio 2023','https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/17.05.00_60/ts_138401v170500p.pdf'),
 ('S4','Oracle','Data Integrity','documentación consultada el 4 noviembre 2026','https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-integrity.html'),
 ('S5','MongoDB','Data Modeling','consulta 4 noviembre 2026','https://www.mongodb.com/docs/manual/data-modeling/'),
 ('S6','MongoDB','Schema Validation','consulta 4 noviembre 2026','https://www.mongodb.com/docs/manual/core/schema-validation/'),
 ('S7','MongoDB','Atomicity and Transactions','consulta 4 noviembre 2026','https://www.mongodb.com/docs/manual/core/write-operations-atomicity/'),
 ('S8','Oracle','DBMS DATAPUMP','consulta 4 noviembre 2026','https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_DATAPUMP.html'),
 ('S9','MongoDB','mongodump y mongorestore','consulta 4 noviembre 2026','https://www.mongodb.com/docs/database-tools/mongorestore/'),
 ('S10','INEI','Sistema de consulta de códigos estandarizados','catálogo UBIGEO 2026 descargado 4 noviembre 2026','https://webapp.inei.gob.pe:8443/sisconcode/main.htm'),
]

class Diagram:
 def __init__(self,name,title,w=2400,h=1700):
  self.name=name;self.w=w;self.h=h;self.im=Image.new('RGB',(w,h),'white');self.d=ImageDraw.Draw(self.im)
  self.svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>']
  self.text(65,35,title,42,True);self.text(65,h-55,'Elaboración propia. PK clave primaria; FK referencia Oracle; UQ unicidad. Líneas discontinuas indican referencia lógica.',21)
 def text(self,x,y,t,size=25,b=False,color=NAVY):
  f=ImageFont.truetype(BOLD if b else FONT,size);self.d.text((x,y),t,font=f,fill=color)
  self.svg.append(f'<text x="{x}" y="{y+size*.88}" font-family="Arial" font-size="{size}" font-weight="{700 if b else 400}" fill="{color}">{html.escape(t)}</text>')
 def line(self,points,dash=False,color=TEAL):
  if dash:
   for a,b in zip(points,points[1:]):
    length=((b[0]-a[0])**2+(b[1]-a[1])**2)**.5
    for j in range(0,int(length),18):
     q=lambda v:(a[0]+(b[0]-a[0])*v/length,a[1]+(b[1]-a[1])*v/length)
     self.d.line([q(j),q(min(j+10,length))],fill=color,width=4)
  else:self.d.line(points,fill=color,width=4)
  self.svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+f'" fill="none" stroke="{color}" stroke-width="4"'+(' stroke-dasharray="10 8"' if dash else '')+'/>')
 def box(self,x,y,w,title,lines,size=24):
  h=68+len(lines)*(size+9)+18
  self.d.rectangle((x,y,x+w,y+h),fill='white',outline=NAVY,width=3);self.d.rectangle((x,y,x+w,y+55),fill=NAVY)
  self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white" stroke="{NAVY}" stroke-width="3"/><rect x="{x}" y="{y}" width="{w}" height="55" fill="{NAVY}"/>')
  self.text(x+18,y+12,title,size+2,True,'#ffffff')
  for i,t in enumerate(lines):self.text(x+18,y+68+i*(size+9),t,size)
  return (x,y,w,h)
 def save(self):
  self.im.save(FIG/(self.name+'.png'));(FIG/(self.name+'.svg')).write_text(''.join(self.svg)+'</svg>',encoding='utf-8')

def diagrams():
 q=Diagram('01_contexto','Procesos de una operadora y datos asociados',2400,1250)
 boxes=[(80,200,'Contratación',['Cliente y documento','Plan y precio pactado','Contrato y línea activa']),
 (870,200,'Prestación del servicio',['Estación y antenas','Equipos instalados','Consumo y conexiones']),
 (1660,200,'Atención y resolución',['Solicitud del abonado','Diagnóstico y acciones','Cierre y evidencia'])]
 for x,y,t,ls in boxes:q.box(x,y,650,t,ls,30)
 q.line([(730,320),(870,320)]);q.line([(1520,320),(1660,320)])
 q.box(140,710,930,'Datos comerciales en Oracle',['Clientes, planes, contratos y líneas','Pagos y solicitudes de atención','Claves y restricciones declarativas'],28)
 q.box(1330,710,930,'Historial técnico en MongoDB',['Consumos, señal, conexiones y eventos','Logs y reportes con documentos anidados','Referencias lógicas a recursos Oracle'],28)
 q.text(80,1120,'Prototipo académico. No realiza cobro bancario, provisión de red ni mediciones físicas.',25);q.save()
 q=Diagram('02_red','Red móvil y alcance del prototipo',2400,1100)
 for x,t,ls in [(70,'Terminal del abonado',['Línea y servicio contratado','Voz, datos y SMS']), (650,'Acceso radio',['Antena y estación base','Mediciones de señal']), (1230,'Transporte y núcleo',['Conectividad del operador','Fuera de la simulación']), (1810,'Servicios',['Sesiones y consumo','Eventos operativos'])]:
  q.box(x,220,500,t,ls,27)
 for x in [570,1150,1730]:q.line([(x,340),(x+80,340)])
 q.box(500,680,1400,'Plataforma de operaciones',['Relaciona inventario, atención y registros técnicos sintéticos.','No implementa protocolos radio ni funciones del núcleo móvil.'],31)
 q.text(70,1000,'Esquema didáctico simplificado basado en ETSI TS 138 401 [S3]. No representa una topología real.',24);q.save()
 # Modelo físico de las nueve tablas, con campos y relaciones resumidas en vías dedicadas.
 q=Diagram('03_ER_negocio','Modelo físico Oracle de negocio',2600,1850)
 layout={'CLIENTE':(60,150),'CONTRATO':(920,150),'PLAN_SERVICIO':(1780,150),'LINEA':(60,720),'PAGO':(920,720),'ESTACION_BASE':(1780,720),'SOLICITUD_ATENCION':(60,1270),'ANTENA':(920,1270),'EQUIPO':(1780,1270)}
 for name,(x,y) in layout.items():
  lines=[]
  for definition in D['tables'][name]:
   if definition.startswith(('CHECK','CONSTRAINT')):continue
   parts=definition.split();flags=(' PK' if 'PRIMARY KEY' in definition else '')+(' FK' if 'REFERENCES' in definition else '')+(' UQ' if 'UNIQUE' in definition else '')
   lines.append(parts[0]+' '+parts[1]+flags)
  
  if name=='CLIENTE':lines.append('UQ (tipo_documento, numero_documento)')
  q.box(x,y,750,name,lines,23)
 # Canales entre columnas y filas. Cada etiqueta explicita la cardinalidad real.
 for pts,label,pos in [([(810,250),(920,250)],'1 a 0..N',(815,205)), ([(1780,300),(1670,300)],'1 a 0..N',(1675,255)),
  ([(920,400),(860,400),(860,680),(430,680),(430,720)],'Contrato 1 a 0..1 línea',(470,637)),
  ([(1290,492),(1290,720)],'1 a 0..N',(1320,610)), ([(440,998),(440,1270)],'1 a 0..N',(460,1160)),
  ([(2150,1062),(2150,1210),(1300,1210),(1300,1270)],'Estación 1 a 0..N antenas',(1490,1170)),
  ([(2250,1062),(2250,1270)],'1 a 0..N',(2280,1200))]:
  q.line(pts);q.text(*pos,label,21)
 q.save()
 q=Diagram('04_documentos','Modelo de documentos MongoDB',2600,1750)
 for n,(name,definition) in enumerate(D['collections'].items()):
  schema=definition['validator'].get('$jsonSchema',definition['validator'].get('$and',[{}])[0].get('$jsonSchema'))
  ls=[]
  for key,spec in schema['properties'].items():
   typ=spec['bsonType'];typ='/'.join(typ) if isinstance(typ,list) else typ
   if 'properties' in spec:typ='{'+', '.join(spec['properties'])+'}'
   if typ=='array':typ='[documentos]' if spec['items'].get('bsonType')=='object' else '[id]'
   ls.append((key+' : '+typ)[:79])
  x=70+(n%3)*850;y=160+(n//3)*770
  q.box(x,y,790,name,ls,22)
 q.text(70,1600,'Cada _id identifica un documento. id_linea, id_antena, id_equipo, id_estacion e id_solicitud son referencias externas.',23);q.save()
 q=Diagram('05_auxiliares','Modelos auxiliares y seguridad de las referencias',2400,1300)
 q.box(80,180,660,'UBIGEO_PERU',['ubigeo PK','departamento, provincia, distrito','1893 códigos del catálogo INEI'],29)
 q.box(880,180,660,'ESTACION_UBIGEO',['id_estacion PK y FK','ubigeo FK','Una clasificación por estación'],29)
 q.box(1680,180,640,'ESTACION_BASE',['id_estacion PK','Inventario de estaciones','Distrito consistente en la web'],29)
 q.line([(740,290),(880,290)]);q.text(750,235,'1 a N',23);q.line([(1540,290),(1680,290)]);q.text(1548,235,'0..1 a 1',22)
 q.box(90,700,1000,'AUDITORIA_WEB en Oracle',['usuario, fecha y operación','entidad y registro afectado','antes, después y versiones','Sin FK al registro que puede eliminarse'],29)
 q.box(1320,700,1000,'auditoria_web en MongoDB',['Documento y evento en la misma transacción','Datos normalizados antes y después','Operador agrega y consulta el historial','Lector únicamente consulta'],29);q.save()
 # PDF de modelos, una hoja A3 por figura, con fuentes SVG aparte.
 c=canvas.Canvas(str(OUT/'Modelos_y_mapas.pdf'),pagesize=landscape(A3));w,h=landscape(A3)
 for name in ['01_contexto','02_red','03_ER_negocio','04_documentos','05_auxiliares']:
  im=Image.open(FIG/(name+'.png'));iw,ih=im.size;scale=min((w-50)/iw,(h-50)/ih)
  c.drawImage(str(FIG/(name+'.png')),(w-iw*scale)/2,(h-ih*scale)/2,iw*scale,ih*scale);c.showPage()
 c.save()

doc=Document();sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(1.8);sec.bottom_margin=Cm(1.7);sec.left_margin=Cm(1.9);sec.right_margin=Cm(1.9)
sec.different_first_page_header_footer=True
for name in ['Normal','Body Text']:
 s=doc.styles[name];s.font.name='Arial';s.font.size=Pt(10);s.paragraph_format.space_after=Pt(6)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
for name,size in [('Title',26),('Heading 1',19),('Heading 2',14),('Heading 3',11)]:
 s=doc.styles[name];s.font.name='Arial';s.font.size=Pt(size);s.font.color.rgb=RGBColor.from_string('000000' if name=='Title' else '13354B')
doc.core_properties.title='Plataforma de operaciones de telecomunicaciones'
doc.core_properties.author='Jesús Cordova Cornejo'
sec.header.paragraphs[0].text='UNIVERSIDAD RICARDO PALMA     BASE DE DATOS II     2026 2'
sec.header.paragraphs[0].runs[0].font.size=Pt(8)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.RIGHT
foot.add_run('Telecomunicaciones  |  ')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)

def p(t,style=None):return doc.add_paragraph(t,style)
def heading(t,level=1):return doc.add_heading(t,level)
def page(t):doc.add_page_break();heading(t)
def table(headers,rows,widths=None,size=8.6):
 t=doc.add_table(rows=1, cols=len(headers));t.style='Light Shading Accent 1';t.autofit=False
 if not widths:widths=[17.2/len(headers)]*len(headers)
 for col,width in zip(t.columns,widths):col.width=Cm(width)
 for i,h in enumerate(headers):t.rows[0].cells[i].text=h
 repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
 for row in rows:
  for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
 for row in t.rows:
  for i,cell in enumerate(row.cells):
   cell.width=Cm(widths[i])
   for para in cell.paragraphs:
    para.paragraph_format.space_after=Pt(3);para.paragraph_format.space_before=Pt(2)
    for run in para.runs:run.font.size=Pt(size)
  pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
 return t
def image(name,caption,width=17):
 pp=p('');pp.alignment=WD_ALIGN_PARAGRAPH.CENTER;pp.add_run().add_picture(str(FIG/(name+'.png')),width=Cm(width))
 cp=p(caption);cp.runs[0].italic=True;cp.runs[0].font.size=Pt(8)
def shot(rel,caption):
 pp=p('');pp.add_run().add_picture(str(ROOT/rel),width=Cm(17));cp=p(caption);cp.runs[0].font.size=Pt(8)
def code(t):
 pp=p('');pp.paragraph_format.space_after=Pt(6)
 r=pp.add_run(t);r.font.name='Consolas';r.font.size=Pt(7.5)

def report():
 p('UNIVERSIDAD RICARDO PALMA');p('Facultad de Ingeniería');p('Escuela Profesional de Ingeniería Informática')
 p('');doc.add_paragraph('Plataforma de operaciones de telecomunicaciones',style='Title')
 p('Informe de implementación con Oracle y MongoDB',style='Subtitle');p('Base de Datos II 2026 2');p('Tema e del proyecto de laboratorio')
 p('');table(['Integrante','Código'],[['Jesús Cordova Cornejo','202212095'],['Segundo integrante pendiente de confirmar','Pendiente']],[12,5.2],10)
 p('Docente pendiente de confirmar');p('Sección pendiente de confirmar');p('Lima, 4 de noviembre de 2026')
 p('Documento técnico preparado con las evidencias del proyecto. Los datos representan una empresa ficticia y no corresponden a abonados reales. La identificación académica pendiente debe completarse antes de presentar el trabajo.')
 page('Resumen y alcance')
 p('Se implementó un prototipo académico que reúne la gestión comercial de una operadora y su historial técnico. Oracle conserva clientes, planes, contratos, líneas, pagos, infraestructura y solicitudes. MongoDB almacena consumo, mediciones, conexiones, eventos, logs e informes. Dos interfaces, una de escritorio y otra web, utilizan los mismos datos de negocio.')
 p('La base de demostración contiene 30 filas en cada una de nueve tablas Oracle y 30 documentos en cada una de seis colecciones MongoDB: 450 registros de negocio. La versión web incorpora UBIGEO, reportes exportables, validación de formularios, auditoría persistente y detección de ediciones obsoletas. Las exportaciones nativas se restauraron en destinos lógicos separados dentro de los mismos servidores locales.')
 p('Este sistema administra registros de una operación simulada. No realiza provisión de red, facturación fiscal, pagos bancarios, medición radioeléctrica, verificación de identidad estatal ni atención regulatoria de reclamos. Sus reglas son decisiones académicas de diseño.')
 heading('Objetivo general',2);p('Diseñar, implementar y verificar una plataforma que combine integridad relacional y documentos técnicos anidados, con CRUD, permisos diferenciados e interfaces de uso, cumpliendo los entregables del proyecto de laboratorio.')
 heading('Guía de lectura',2)
 for item in ['Contexto y procesos de la empresa','Asignación de información a cada motor','Modelo y diccionario Oracle','Modelo y diccionario MongoDB','Seguridad y acceso','Aplicación e integración','Pruebas y evidencias','Respaldo y restauración','Conclusiones y límites','Referencias y entrega']:p(item,'List Bullet')
 page('Correspondencia con el enunciado')
 p('Fuente académica: DB2_proyecto_enunciado 26-2.pdf, páginas 1 a 3. El tema e figura en la página 1. Las siguientes especificaciones técnicas son la implementación elegida por el proyecto; el enunciado no fija la cantidad de tablas, el framework ni la arquitectura de la interfaz.')
 table(['Rubro y puntaje','Evidencia del proyecto','Estado'],[
 ['Contexto 3 puntos','Investigación citada, mapas y justificación de motores','Preparado'],
 ['Bases de datos 4 puntos','ER, modelos de documentos, diccionarios, índices y permisos','Preparado'],
 ['Implementación 4 puntos','Scripts, 450 muestras y dumps nativos restaurados','Verificado técnicamente'],
 ['Pruebas y simulación 5 puntos','CRUD, permisos, restricciones y registros de ejecución','Verificado técnicamente'],
 ['Interfaz 2 puntos','Escritorio y web funcionales con los 15 módulos','Implementado'],
 ['Seguimiento 2 puntos','Respuestas y avances consultados durante las clases','Depende del equipo y docente'],
 ['Exposición semana 15','Presentación y guion de demostración','Preparados para ensayo']],[4.2,9.2,3.8])
 p('La frase de al menos 30 registros en cada uno se atendió con 30 por tabla y colección de negocio. Las tablas y colecciones auxiliares responden a su función: el catálogo UBIGEO tiene 1893 códigos y la clasificación tiene 30 estaciones. Auditoría contiene los eventos efectivamente generados, sin rellenarlos para simular actividad.')
 p('No se afirma una nota obtenida ni se acredita asistencia, seguimiento en clase o exposición. Falta confirmar el segundo integrante, el docente y la sección, además de ensayar la demostración en el equipo que utilizarán.')
 page('Contexto de las telecomunicaciones en Perú')
 p('Una operadora debe relacionar quién contrata un servicio, qué condiciones acepta, qué línea utiliza y qué infraestructura permite prestarlo. El pago y la atención requieren información estable; las conexiones y los incidentes generan historias con fechas y detalles variables. Separar esos datos sin perder sus relaciones es el problema de almacenamiento elegido.')
 p('OSIPTEL informó que al cierre de 2025 más de 43 millones de líneas estaban habilitadas, y 38.2 millones registraron tráfico durante los últimos tres meses de ese año. Son indicadores distintos: habilitación y actividad no equivalen. Estas cifras contextualizan el sector, pero no representan el volumen de este prototipo ni justifican una capacidad de producción no medida. [S1]')
 image('02_red','Figura 1. Relación conceptual entre abonado, acceso radio y servicios. Elaboración propia a partir de [S3].')
 p('En una red real, el acceso radio y el núcleo desempeñan funciones especializadas. La separación entre nodos de acceso e interfaces de red aparece en la arquitectura NG RAN de ETSI y 3GPP. El proyecto conserva una representación administrativa de estaciones, antenas y equipos, sin implementar esas interfaces o protocolos. [S3]')
 page('Procesos y relaciones del negocio')
 image('01_contexto','Figura 2. Mapa conceptual de la operación. Elaboración propia.')
 heading('Contratación y pagos',2)
 p('El operador registra al cliente y selecciona un plan vigente. El contrato conserva el precio pactado para evitar que una modificación posterior del catálogo altere las condiciones históricas. Cada contrato admite como máximo una línea en el modelo implementado. Un contrato puede registrar varios pagos y cada número de operación debe ser único. No se modela una factura tributaria ni una pasarela bancaria.')
 heading('Operación y atención',2)
 p('Las antenas y equipos pertenecen a una estación. Una línea produce consumos y conexiones; una antena recibe mediciones y eventos. La solicitud de atención nace en Oracle y el informe técnico amplía el caso en MongoDB con diagnóstico, acciones y rutas de evidencia. Un fallo de antena exige indicar la antena afectada, para distinguirlo de una alarma general de estación.')
 p('OSIPTEL ofrece consultas de cobertura por ubicación, operador y tecnología. La cobertura declarada y el desempeño experimentado son conceptos relacionados pero diferentes. Por ello el proyecto separa ubicación de infraestructura y mediciones de señal; sus datos simulados no se presentan como cobertura oficial ni como resultados de supervisión. [S2]')
 page('Decisiones de almacenamiento')
 p('Oracle se eligió para entidades con identificadores estables, unicidad, relaciones de dependencia y reglas monetarias o temporales. Sus restricciones permiten rechazar datos inválidos independientemente de la interfaz que intente escribirlos. [S4]')
 p('MongoDB se eligió para registros técnicos con detalles variables y conjuntos acotados de subdocumentos. Las acciones de un informe se leen con su diagnóstico, por lo que se embeben; la identidad de una línea o antena permanece en Oracle y se referencia mediante un identificador estable. El uso de documentos no elimina la necesidad de validar tipos o definir índices. [S5, S6]')
 table(['Información','Destino','Justificación aplicada'],[
 ['Clientes, planes y contratos','Oracle','Unicidad, claves y precio histórico'],['Líneas, pagos y atención','Oracle','Dependencias, importes y estados'],['Estaciones, antenas y equipos','Oracle','Inventario relacionado por FK'],['Consumo, señal y conexiones','MongoDB','Registros temporales y métricas anidadas'],['Eventos, fallos y logs','MongoDB','Detalles y contexto técnico variable'],['Informes de incidencias','MongoDB','Diagnóstico con acciones y evidencias embebidas']],[5.6,2.3,9.3])
 p('La flexibilidad documental es una decisión de modelado, no una promesa de mayor rendimiento. No se ejecutó una comparación de carga entre motores ni se configuró particionamiento o una colección time series. Las referencias entre ambos motores son lógicas: MongoDB no impone una FK sobre Oracle.')
 page('Modelo relacional y reglas de negocio')
 p('El archivo Modelos_y_mapas.pdf y las versiones SVG contienen el modelo físico legible en A3. El modelo principal comprende nueve tablas; las tablas de geografía y auditoría se documentan por separado. Las PK usan identity y las muestras tienen identificadores del 1 al 30; las nuevas altas comienzan a partir de 1000.')
 table(['Relación','Cardinalidad y regla'],[
 ['CLIENTE con CONTRATO','Un cliente puede tener cero o varios contratos; cada contrato tiene un cliente.'],['PLAN_SERVICIO con CONTRATO','Un plan puede utilizarse en varios contratos; cada contrato conserva su precio pactado.'],['CONTRATO con LINEA','Un contrato admite cero o una línea; LINEA.id_contrato es UNIQUE. El alta activa crea ambos registros juntos.'],['CONTRATO con PAGO','Un contrato puede tener varios pagos; cada pago pertenece a un contrato.'],['LINEA con SOLICITUD_ATENCION','Una línea puede tener varias solicitudes.'],['ESTACION_BASE con ANTENA y EQUIPO','Cada recurso pertenece a una estación. Una estación puede tener varios recursos.']],[5.6,11.6])
 p('Las fechas técnicas se interpretan como UTC y se muestran en hora de Lima. Las fechas civiles de contrato e instalación no se desplazan como instantes. Los importes se muestran en soles. El formato de un DNI o RUC solo se valida por longitud y caracteres: no verifica identidad ni consulta registros oficiales.')
 for name in D['oracle_meta']['tablas']:
  page('Diccionario de '+name.lower().replace('_',' '))
  cols=[row for row in D['oracle_meta']['columnas'] if row[0]==name]
  rules=[row for row in D['oracle_meta']['restricciones'] if row[0]==name]
  rows=[]
  for row in cols:
   _,col,typ,length,prec,scale,nullable,charused,charlen,identity=row
   if typ=='VARCHAR2':typ+=f'({charlen})'
   elif typ=='NUMBER' and prec:typ+=f'({prec}'+(f',{scale}' if scale else '')+')'
   flags=[]
   for rule in rules:
    if col in rule[3]:
     if rule[1] in ('P','U'):flags.append('PK' if rule[1]=='P' else 'UQ compuesto' if len(rule[3])>1 else 'UQ')
     if rule[1]=='R':flags.append('FK '+rule[4]+'.'+','.join(rule[5]))
   if identity=='YES':flags.append('Identity')
   rows.append([col.lower(),typ,'Sí' if nullable=='N' else 'No',', '.join(flags) or 'Ver reglas'])
  table(['Campo','Tipo Oracle','Obligatorio','Claves y relación'],rows,[4.7,4.1,2.1,6.3])
  checks=[rule[2] for rule in rules if rule[1]=='C' and rule[2] and not re.fullmatch(r'"?\w+"?\s+IS\s+NOT\s+NULL',rule[2].strip(),re.I)]
  heading('Restricciones e índices',2)
  for check in checks:p(check)
  inds=[idx for idx in D['oracle_meta']['indices'] if idx[0]==name]
  if name=='AUDITORIA_WEB':p('Índices lógicos: (fecha DESC, id DESC); (entidad, registro, fecha DESC); (operacion); clave primaria única (id). Los índices descendentes utilizan columnas internas de Oracle.')
  else:p('Índices lógicos: '+'; '.join(', '.join(c[0]+(' DESC' if c[1]=='DESC' else '') for c in idx[4])+(' único' if idx[1]=='UNIQUE' else '') for idx in inds)+'.')
  if name=='AUDITORIA_WEB':p('No se impone una FK hacia el registro auditado, porque el historial debe permanecer tras su eliminación. El operador puede INSERT y SELECT; no puede UPDATE ni DELETE. Antes y después son snapshots JSON en CLOB, no campos editables de negocio.')
  if name=='ESTACION_UBIGEO':p('La PK también es FK a la estación y usa ON DELETE CASCADE. La clasificación se elimina junto con una estación borrable; el catálogo conserva sus códigos. La web guarda estación y clasificación en una transacción.')
  if name=='UBIGEO_PERU':p('Catálogo INEI 2026 de 1893 códigos. El código de seis caracteres mantiene ceros iniciales. El operador únicamente consulta este catálogo. La normalización de ubigeo se apoya en la fuente oficial [S10].')
 page('Modelo documental e integración')
 p('La base telecom_operaciones contiene seis colecciones de negocio y una colección de auditoría web. _id identifica cada documento y version_esquema mantiene el valor 1. Esta versión de esquema es distinta de la huella _version utilizada por la API para detectar ediciones obsoletas.')
 p('Los campos metricas y ubicacion agrupan componentes de una medición. Los arrays acciones y evidencias pertenecen al informe que los contiene. Las rutas de evidencia son relativas al proyecto; no se cargan fotografías o archivos binarios al servidor. detalle y contexto permiten datos técnicos adicionales. El validador no cierra todos los objetos libres a campos adicionales.')
 image('05_auxiliares','Figura 3. Modelos auxiliares y conservación de auditoría. Elaboración propia.')
 p('Los identificadores id_linea, id_antena, id_equipo, id_estacion e id_solicitud se comprueban contra Oracle antes de las escrituras de la aplicación. Esta comprobación no equivale a una transacción distribuida. Un escritor externo o una carrera entre motores puede dejar inconsistencias; falta un proceso periódico de reconciliación.')
 p('La colección auxiliar auditoria_web utiliza _id e id de tipo string, fecha de tipo date, usuario, entidad, registro, accion y operacion como strings, antes y despues como snapshots o null, y version_antes y version_despues como huellas o null. accion admite CREAR, EDITAR o ELIMINAR. Sus índices cubren (fecha DESC, id DESC), (entidad, registro, fecha DESC), operacion y la clave _id. El validador exige los identificadores, fecha, usuario, entidad, registro, accion, operacion y ambos snapshots.')
 for name,spec in D['collections'].items():
  page('Diccionario de '+name.replace('_',' '))
  fs=D['fields'][name];rows=[['_id','objectId','Sí','Clave propia del documento']]
  for key,field in fs.items():
   s=field.get('spec',{});typ=s.get('bsonType',field['kind']);typ='/'.join(typ) if isinstance(typ,list) else typ
   details=[]
   if field.get('enum'):details.append('Valores '+', '.join(map(str,field['enum'])))
   for k,label in [('minimum','Mínimo'),('maximum','Máximo')]:
    if k in s:details.append(f'{label} {s[k]}')
   if key.startswith('id_'):details.append('Referencia lógica a Oracle')
   if typ=='array':details.append('Elementos '+str(s.get('items',{}).get('bsonType','')))
   rows.append([key,typ,'Sí' if field['required'] else 'No','; '.join(details) or 'Ver validador JSON completo'])
  table(['Campo o ruta','Tipo BSON','Obligatorio','Regla'],rows,[4.6,4.1,2,6.5],8)
  p('Índices de consulta: '+'; '.join(', '.join(k+(' DESC' if order==-1 else ' ASC') for k,order in idx) for idx in spec['indexes'])+'. Además existe el índice automático de _id.')
  business={'consumos_servicio':'DATOS exige MB; VOZ exige MIN; SMS exige unidad SMS y cantidad entera. No se suman unidades diferentes en un único total.',
   'mediciones_senal':'metricas exige rsrp_dbm, rsrq_db y sinr_db. La ubicación opcional limita latitud y longitud; no se aplican umbrales regulatorios ni se infiere cobertura.',
   'registros_conexion':'Si existe fin, debe ser mayor o igual a inicio. Los resultados distintos de EXITOSA requieren motivo.',
   'eventos_red':'FALLO_ANTENA requiere id_antena. La aplicación comprueba que la antena y el equipo pertenezcan a la estación indicada.',
   'logs_tecnicos':'nivel admite INFO, WARN o ERROR. contexto es un objeto libre; correlacion es opcional.',
   'reportes_incidencia':'acciones contiene documentos con fecha, descripción y autor. evidencias contiene nombre, ruta y tipo. recursos relaciona los ids de antenas y equipos.'}
  p(business[name]);p('Ejemplo completo: anexos/documentos_ejemplo.json. El validador exacto está en mongodb/01_colecciones.js y mongodb/modelo.json; los campos anidados conservan sus restricciones. [S6]')
 page('Seguridad y controles de acceso')
 table(['Capa','Operación','Consulta'],[['Oracle','TELECOM_APP con CRUD en negocio','TELECOM_LECTOR con SELECT'],['MongoDB','telecom_app con CRUD en seis colecciones','telecom_lector con find'],['Auditoría','Agregar y consultar eventos','Consultar eventos'],['Catálogo UBIGEO','Solo consulta','Solo consulta'],['Web','operador con sesión y CSRF','consulta con sesión sin escrituras']],[4,6.6,6.6])
 p('La web conserva cookies HttpOnly y SameSite Strict, verifica origen y exige un token CSRF para escribir. El servidor valida los permisos y las cuentas de base de datos proporcionan otra barrera de acceso. Las consultas usan parámetros y una lista permitida de tablas, colecciones y columnas. El navegador no recibe claves de Oracle o MongoDB.')
 p('Windows DPAPI protege las credenciales locales en BD2 Tools. Los entregables excluyen credentials.xml, configuraciones con secretos, keyfiles y contraseñas. El respaldo Oracle omite USER y GRANT y el archivo MongoDB omite usuarios con sus verificadores. Los permisos se documentan por separado para reconstruirlos con claves nuevas.')
 p('El servidor escucha únicamente en 127.0.0.1. El HTTP local no constituye un despliegue público. Las sesiones y el control de intentos de acceso siguen en memoria, por lo que un reinicio exige iniciar sesión otra vez. Las cuentas web continúan compartidas; aún no existe administración de usuarios individuales.')
 heading('Auditoría y concurrencia',2)
 p('Las escrituras web guardan registro y evento dentro de la misma transacción de su motor. Oracle usa AUDITORIA_WEB; MongoDB usa una transacción sobre documento y auditoria_web en el replica set local bd2rs de un nodo. Ese nodo permite transacciones pero no proporciona redundancia. El historial conserva usuario, fecha, operación, valores anteriores y nuevos. [S7]')
 p('Cada lectura web devuelve una huella del estado. PUT y DELETE requieren If Match: una petición sin versión recibe 428 y una versión antigua recibe 409. Oracle bloquea y vuelve a leer la fila; MongoDB compara dentro de la transacción. El formulario conserva el borrador ante un conflicto. La huella representa el contenido y no es un contador histórico monotónico.')
 p('El código de escritorio permanece intacto: sus escrituras no generan auditoría web ni exigen una versión anterior. Sí invalidan una edición web cuando cambian su contenido. Administradores y propietarios conservan facultades sobre las bases; el historial no es un archivo firmado resistente a un administrador comprometido.')
 page('Arquitectura e interfaz de uso')
 p('La versión web utiliza React y TypeScript, Vite, Tailwind y componentes de shadcn ui. FastAPI sirve la API y la interfaz compilada en el mismo origen. Los drivers python oracledb y PyMongo realizan el acceso a datos. La versión Tkinter y ttk se conserva para comparar; ambas acceden a las mismas bases de negocio.')
 shot('evidencias/web/02-resumen.png','Figura 4. Resumen de operaciones con datos de demostración. Captura real de la aplicación.')
 p('Los 15 módulos permiten listar, filtrar, buscar y ejecutar CRUD según el rol. Los formularios muestran validaciones junto al campo, preservan el contenido ante errores y buscan referencias por nombres legibles. Departamento, provincia y distrito están vinculados. El expediente combina el servicio comercial con consumo, conexiones e informes.')
 page('Consultas integradas y reportes')
 shot('evidencias/reportes/03-pagos-mensuales.png','Figura 5. Reporte mensual de pagos. La captura corresponde a los datos sintéticos del proyecto.')
 p('Los reportes incluyen pagos, consumos, solicitudes y eventos. El periodo mensual se interpreta con límites de Lima. Los ingresos consideran pagos REGISTRADO y excluyen ANULADO. El consumo agrupa por servicio y unidad; los eventos admiten filtros por estación y ubicación actual del inventario. Se generan CSV y PDF y las exportaciones están limitadas a 5000 filas por consulta.')
 p('El expediente no usa un JOIN físico entre Oracle y MongoDB. La aplicación consulta el servicio Oracle y recupera documentos relacionados por identificadores. La clasificación geográfica de un evento se deriva de la estación asociada, no de una geolocalización exacta de cada abonado. La clasificación actual no sustituye un historial de cambios de ubicación.')
 page('Pruebas y evidencias')
 p('Las ejecuciones y capturas se conservan en evidencias. El conjunto web incluye autenticación, CSRF, los 15 CRUD, formatos peruanos, referencias, reportes, geografía, auditoría, concurrencia y rechazo de archivos de respaldo alterados. Las pruebas originales verifican escritorio, datos peruanos y controles de interfaz. Los logs de la ejecución consolidada están en evidencias/entrega_web.log y entrega_escritorio.log.')
 table(['Conjunto','Resultado comprobado','Evidencia'],[['Pruebas web y protección de respaldos','37 pruebas aprobadas','entrega_web.log'],['Escritorio y muestras de Perú','11 pruebas aprobadas','entrega_escritorio.log'],['Navegación general Chrome','7 escenarios, sin errores registrados','web/resultado-navegador.json'],['Formularios Chrome','6 escenarios','formularios/resultado.json'],['Auditoría Chrome','7 escenarios','auditoria/resultado-navegador.json'],['Restauración nativa','Datos y estructuras iguales al respaldo','respaldos/ultima_restauracion.json']],[5.5,5.8,5.9])
 p('Dos escritores de una misma versión producen un guardado y un conflicto en los casos de prueba. También se simula una falla de auditoría y se comprueba la reversión de altas, cambios y bajas. Estos resultados verifican corrección funcional; no constituyen una prueba de carga o una medición de rendimiento de producción.')
 p('Los registros temporales de negocio se eliminan o revierten. Los eventos de auditoría de las pruebas permanecen como historial real de esas operaciones; por ello sus conteos crecen y no deben confundirse con las 450 muestras de negocio. Las evidencias históricas se identifican por fecha y algunas capturas preceden a la incorporación del historial en el menú.')
 page('Respaldos y restauración')
 b=D['backup'];m=b['manifiesto'];r=b['restauracion']
 p('El paquete nativo utiliza Data Pump para Oracle y mongodump con archivo comprimido para MongoDB. Durante la captura se pausa la web y se bloquean las escrituras de las tablas y de la instancia MongoDB del proyecto. Oracle utiliza FLASHBACK SCN. Los archivos se transfieren mediante BFILE y UTL FILE para evitar dependencia de la copia de Docker. [S8, S9]')
 table(['Dato','Resultado del paquete'],[['Fecha UTC del respaldo',m['creado_utc']],['SCN Oracle',m['oracle_scn']],['Negocio Oracle y MongoDB','270 filas y 180 documentos'],['Tablas y colecciones incluidas','12 tablas Oracle y 7 colecciones MongoDB'],['Oracle restaurado',m['destinos_prueba']['oracle']],['MongoDB restaurado',m['destinos_prueba']['mongo']],['Estado',m['estado']],['Filas totales restauradas',r['filas_oracle']],['Documentos totales restaurados',r['documentos_mongo']]], [6,11.2])
 p('Se compararon huellas del contenido completo, columnas, restricciones, índices, identidades, validadores y opciones. Se ejecutaron pruebas CRUD en las copias y se revirtieron sus datos temporales. Las FK restauradas apuntan al nuevo esquema. Las cuentas de aplicación no pueden leer los destinos de prueba; la cuenta Oracle del destino quedó bloqueada. Los datos y permisos del origen permanecieron sin cambios durante esa prueba.')
 p('La restauración fue lógica en los mismos servidores locales, no una instalación acreditada en otro equipo. Los dumps no incluyen Windows, Docker, usuarios con claves, DPAPI ni el keyfile. La recuperación requiere preparar un entorno compatible y configurar claves nuevas. Las instrucciones están en RESPALDOS_Y_RESTAURACION.md. El archivo SHA256 permite verificar integridad accidental, sin constituir una firma digital.')
 page('Conclusiones y límites del proyecto')
 p('La implementación demuestra una distribución coherente entre entidades relacionadas y documentos técnicos. Oracle aplica restricciones a datos comerciales y al inventario; MongoDB conserva estructuras anidadas con tipos e índices definidos. Las interfaces permiten ejecutar los procesos de demostración sin entregar credenciales de las bases al navegador.')
 p('Las pruebas muestran CRUD, denegación de permisos y recuperación de los datos desde archivos nativos. La auditoría y el control de versiones mejoran las escrituras de la web. El paquete proporciona scripts, modelos, diccionarios y evidencias para revisar esas afirmaciones.')
 table(['Límite actual','Trabajo posterior'],[['Cuentas compartidas','Crear cuentas por persona para atribución individual'],['Referencias entre motores','Reconciliación periódica y procedimiento de reparación'],['Sesiones en memoria','Almacenamiento persistente y política de revocación'],['Operación local','Supervisión del proceso, recuperación automática y monitoreo'],['Carga no medida','Evaluar latencia, volumen y concurrencia con datos ampliados'],['Escritorio conservado','Decidir si se incorporan las nuevas reglas sin perder la comparación']],[6,11.2])
 p('Antes de entregar se deben completar los datos académicos pendientes, confirmar con el docente el formato de recepción, ensayar en el equipo de exposición y acreditar el seguimiento real en clases. Estas acciones no se sustituyen con documentación generada.')
 page('Referencias y trazabilidad')
 p('Enunciado del proyecto de laboratorio Base de Datos II 2026 2, Universidad Ricardo Palma, páginas 1 a 3. Archivo proporcionado por el estudiante. Se utilizó como requisito académico; no como instrucción para modificar el entorno.')
 for sid,org,title,date,url in SOURCES:p(f'[{sid}] {org}. {title}. {date}.\n{url}')
 p('Fuentes internas: scripts/modelo_telecom.py; oracle/01_esquema.sql; mongodb/modelo.json; scripts/respaldos.py; web_api/changes.py; web_api/validation.py; web_api/geography.py; pruebas y logs de evidencias. Los diccionarios se obtuvieron de la definición implementada y de metadatos Oracle del respaldo, no de una propuesta sin ejecutar.')
 p('Los mapas y esquemas son elaboración propia. Las imágenes de interfaz proceden de capturas del proyecto. El catálogo UBIGEO registra su procedencia y SHA256 en web_api/data/ubigeo_fuente.json. No se incluyen fotografías ni datos de abonados reales.')
 # Elimina líneas decorativas heredadas del estilo Title de Word.
 for parent in (doc._element,doc.styles.element):
  for border in list(parent.xpath('.//w:pBdr')):border.getparent().remove(border)
 doc.save(OUT/'Informe_implementacion.docx')
 # Anexos estructurados completos para no reducir el modelo a una captura.
 (OUT/'documentos_ejemplo.json').write_text(json.dumps(D['examples'],ensure_ascii=False,indent=2),encoding='utf-8')
 (OUT/'fuentes.json').write_text(json.dumps(SOURCES,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':diagrams();report();print('Informe y modelos generados')

