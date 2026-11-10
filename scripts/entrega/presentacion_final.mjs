import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const team=JSON.parse(await fs.readFile(path.join(root,'scripts/entrega/equipo.json'),'utf8'));
const out=path.resolve(process.env.TELECOM_DELIVERY_DIR||path.join(root,`output/entrega_${team.edition}`));
const tmp=path.join(root,`tmp/entrega_${team.edition}/slides`);
const modules=process.env.RUNTIME_NODE_MODULES;
const skill=process.env.TELECOM_PRESENTATION_SKILL;
const python=process.env.RUNTIME_PYTHON;
if(!modules||!skill||!python)throw new Error('Configura el runtime de documentos y la ruta de la herramienta de presentación.');
const {Presentation,PresentationFile}=await import(pathToFileURL(path.join(modules,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const D=JSON.parse(await fs.readFile(path.join(root,'scripts/entrega/datos_modelo.json'),'utf8'));
const cells=D.performance.volumes.flatMap(v=>v.cells);
if(D.performance.state!=='VERIFICADO'||!D.rehearsal_evidence)throw new Error('Faltan evidencias vigentes.');
await fs.mkdir(out,{recursive:true});await fs.mkdir(tmp,{recursive:true});
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#13354B',teal='#087F7A',gray='#536975';
function text(s,value,x,y,w,h,size=28,bold=false,color=navy){
  const sh=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  sh.text=String(value);sh.text.style={fontSize:size,typeface:'Arial',bold,color,wrap:'square',autoFit:'none',insets:0};return sh;
}
function slide(title,notes=''){
  const s=pres.slides.add();s.background.fill='#FFFFFF';
  text(s,title,65,43,1145,104,pres.slides.items.length===1?55:43,true);
  text(s,String(pres.slides.items.length).padStart(2,'0'),1190,674,50,25,16,false,gray);
  s.speakerNotes.text=notes;return s;
}
function lines(s,items,x=75,y=190,w=1100,size=30,gap=84){items.forEach((v,i)=>text(s,v,x,y+i*gap,w,gap-12,size));}
function node(s,label,x,y,w=250,h=90,size=27){
  const n=s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:'#F3F7F8',line:{fill:teal,width:1.5}});
  n.text=label;n.text.style={fontSize:size,typeface:'Arial',color:navy,alignment:'center',verticalAlignment:'middle',insets:10,autoFit:'none'};return n;
}
function connect(s,a,b,fromSide='right',toSide='left'){
  s.shapes.connect(a,b,{kind:'elbow',fromSide,toSide,line:{fill:teal,width:2},tail:{type:'triangle',width:'sm',length:'sm'}});
}
async function image(s,name,x,y,w,h){
  const file=path.join(root,D.rehearsal_evidence,name);
  s.images.add({blob:new Uint8Array(await fs.readFile(file)),contentType:'image/png',alt:name.replace('.png',''),fit:'contain',position:{left:x,top:y,width:w,height:h}});
}
function table(s,values,cols,y=190,height=405,size=23){
  const t=s.tables.add({rows:values.length,columns:values[0].length,left:70,top:y,width:1140,height,columnWidths:cols,values});
  t.borders.assign({style:'solid',fill:'#D9D9D9',width:1});
  for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){
    const cell=t.getCell(r,c);cell.fill=r===0?navy:r%2===0?'#F1F5F6':'#FFFFFF';
    cell.text.style={fontSize:size,typeface:'Arial',color:r===0?'#FFFFFF':navy,bold:r===0,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:10,autoFit:'none',wrap:'square'};
  }
  return t;
}

let s=slide('Plataforma de operaciones\nde telecomunicaciones',
  'Universidad Ricardo Palma. Base de Datos II 2026-2. Tema e. Integrantes confirmados: Jesús Cordova Cornejo 202212095 y Fabrizio Castillo Jorge 202311375. Docente y sección pendientes. Lucía DEMO no es una integrante. Actualización del 10 de noviembre de 2026.');
text(s,'Oracle y MongoDB',70,288,1070,70,46,false,teal);
text(s,team.members[0].name+'\n'+team.members[0].code,72,420,530,96,29);
text(s,team.members[1].name+'\n'+team.members[1].code,650,420,555,96,29);
text(s,'Universidad Ricardo Palma · Base de Datos II · 2026-2',72,584,1110,40,24,false,gray);
text(s,'Docente y sección pendientes de confirmar · Actualización del 10 de noviembre',72,634,1110,32,20,false,gray);

s=slide('Contexto del servicio móvil en Perú',
  'Fuente: OSIPTEL, 27 de febrero de 2026. Cifras del cierre de 2025, no del prototipo ni del total actual. https://www.osiptel.gob.pe/portal-del-usuario/noticias/osiptel-cu%C3%A1ntas-l%C3%ADneas-m%C3%B3viles-hay-en-per%C3%BA-al-cierre-de-2025/ . Checa tu señal, https://checatusenal.osiptel.gob.pe/ , muestra cobertura declarada y distingue cobertura de desempeño.');
text(s,'Más de 43 millones',75,180,1110,80,59,true,teal);
text(s,'Líneas habilitadas al cierre de 2025',80,265,1110,45,29);
text(s,'38,2 millones',75,350,1110,80,59,true,teal);
text(s,'Líneas que cursaron tráfico en el último trimestre de 2025',80,435,1110,60,29);
text(s,'El proyecto usa 900 registros de negocio sintéticos',80,570,1110,60,31,true);

s=slide('Procesos y alcance del proyecto',
  'Mapa de elaboración propia. Relaciona los datos del tema e. La representación de la red es didáctica y no implementa protocolos. Referencia técnica: ETSI TS 138 401 V17.5.0, https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/17.05.00_60/ts_138401v170500p.pdf .');
const p1=node(s,'Contratación',75,190,330),p2=node(s,'Servicio',475,190,330),p3=node(s,'Atención',875,190,330);
connect(s,p1,p2);connect(s,p2,p3);
text(s,'Cliente y plan\nContrato y línea\nPrecio pactado y pagos',80,335,330,200,29);
text(s,'Estaciones y recursos\nConsumo y conexiones\nSeñal y eventos de red',480,335,330,200,29);
text(s,'Solicitud\nDiagnóstico y acciones\nCierre y evidencia',880,335,330,200,29);
text(s,'Sin provisión de red, pagos bancarios ni mediciones físicas',80,585,1110,55,27,false,gray);

s=slide('Distribución entre los motores',
  'Decisiones de diseño propias, contrastadas con el esquema vigente. Oracle Data Integrity: https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-integrity.html . MongoDB Data Modeling: https://www.mongodb.com/docs/manual/data-modeling/ . No se comparó qué producto es más rápido.');
text(s,'Oracle',80,175,500,55,40,true,teal);text(s,'MongoDB',690,175,500,55,40,true,teal);
text(s,'Identidad comercial y acuerdos\nClaves y dependencias\nImportes y restricciones\nInventario y solicitudes',80,275,510,260,29);
text(s,'Registros técnicos por fecha\nMétricas y contextos variables\nAcciones y evidencias anidadas\nValidadores e índices',690,275,510,260,29);
text(s,'Las referencias entre motores son lógicas',80,590,1100,50,30,true);

s=slide('Modelo relacional de negocio',
  'Fuente: scripts/modelo_telecom.py y metadatos Oracle del corte académico. Modelo completo, campos, PK, FK, UNIQUE e índices en Modelos_y_mapas.pdf y el informe. Contrato con línea es 1 a 0..1 por UNIQUE.');
const cl=node(s,'Cliente',70,180,220,75),ct=node(s,'Contrato',390,180,240,75),pl=node(s,'Plan',750,180,220,75);
connect(s,cl,ct);connect(s,pl,ct,'left','right');
const ln=node(s,'Línea',75,355,220,75),pg=node(s,'Pago',410,355,220,75),so=node(s,'Solicitud',75,535,220,75);
connect(s,ct,ln,'bottom','top');connect(s,ct,pg,'bottom','top');connect(s,ln,so,'bottom','top');
const eb=node(s,'Estación base',995,355,220,75),an=node(s,'Antena',765,535,200,75),eq=node(s,'Equipo',1015,535,200,75);
connect(s,eb,an,'bottom','top');connect(s,eb,eq,'bottom','top');
text(s,'9 tablas de negocio\n60 filas en cada una',410,505,350,105,29,true,teal);
text(s,'Contrato 1 a 0..1 línea',700,288,490,42,23,false,gray);

s=slide('Modelo de documentos',
  'Fuente: mongodb/modelo.json y validadores vigentes. Campos, BSON, índices, anidamiento y ejemplos completos en el informe. id_linea, id_antena, id_equipo, id_estacion e id_solicitud son referencias lógicas a Oracle. https://www.mongodb.com/docs/manual/core/schema-validation/ .');
const groups=[['consumos_servicio\nid_linea y fecha\ndetalle {contexto}',75,175],['mediciones_senal\nid_antena y fecha\nmetricas {valores}',475,175],['registros_conexion\nid_linea e intervalo\ndetalle {sesión}',875,175],['eventos_red\nestación y antena\ndetalle {evento}',75,390],['logs_tecnicos\nequipo y fecha\ncontexto {campos}',475,390],['reportes_incidencia\nacciones [documentos]\nevidencias [documentos]',875,390]];
for(const [label,x,y] of groups)node(s,label,x,y,330,160,25);
text(s,'6 colecciones de negocio con 60 documentos cada una',80,605,1110,48,28,true);

s=slide('Arquitectura e interfaz actual',
  `React y TypeScript con FastAPI, python-oracledb y PyMongo. Fuente de la captura: ${D.rehearsal_evidence}/02-resumen.png. Ensayo aislado con 60 por entidad. El escritorio activo utiliza bases independientes; el archivo original conserva sus 13 archivos y hashes. No afirmar que ambas interfaces escriben sobre la misma base.`);
text(s,'React y TypeScript\nAPI con FastAPI\nOracle y MongoDB\n\nEscritorio de comparación\nPython y Tkinter\nBases independientes',70,195,340,400,28);
await image(s,'02-resumen.png',430,165,785,480);

s=slide('Fichas y formularios',
  `Captura real del ensayo: ${D.rehearsal_evidence}/04-ficha-cliente-detalle.png. La interfaz agrupa identidad y contacto, busca referencias por nombres y asocia errores a los campos. Los documentos y números son sintéticos; su formato no verifica identidad real.`);
text(s,'Identificación y estado\nContacto agrupado\nReferencias legibles\nErrores junto al campo\nBorrador preservado',75,220,360,340,29);
await image(s,'04-ficha-cliente-detalle.png',460,165,750,480);

s=slide('Seguridad e identidades',
  'Fuente: oracle/10_identidades.sql, web_api/identity.py, SEGURIDAD_DE_ACCESO.md y evidencias/incorporacion_fabrizio. Hay cinco cuentas: Jesús, Fabrizio, una DEMO y dos compartidas desactivadas. Jesús completó su cambio personal; Fabrizio debe completar el suyo. Usuarios web y roles técnicos de bases son niveles distintos. El esquema de identidad permanece separado.');
table(s,[['Capa','Operador','Consulta'],['Interfaz y API','CRUD autorizado','Lectura; escritura 403'],['Negocio en las bases','Cambios según objeto','Solo lectura'],['Auditoría','Agregar y consultar','Consultar']], [300,420,420],190,300,26);
text(s,'Sesiones en Oracle, scrypt y revocación persistente',80,535,1120,50,30,true,teal);
text(s,'Credenciales de las bases fuera del navegador y de la entrega',80,604,1110,45,25,false,gray);

s=slide('Conflictos y auditoría',
  `Dos pestañas de la misma copia aislada: ${D.rehearsal_evidence}/06-conflicto-detalle.png. La segunda edición recibió 409 y conservó el borrador. Registro y evento se confirman dentro de una transacción de cada motor. No es una transacción distribuida. Referencia: https://www.mongodb.com/docs/manual/core/write-operations-atomicity/ .`);
text(s,'Una versión leída\nDos formularios\nUn guardado\nUn conflicto\n\nHistorial tras la baja',70,195,355,400,29);
await image(s,'06-conflicto-detalle.png',450,155,765,495);

s=slide('Expediente reportes y consistencia',
  'Fuentes: web_api/services.py, reports.py, integrity.py y Operations. El expediente consulta ambos motores por identificadores. Los meses usan Lima; pagos anulados no se suman; consumos se agrupan por unidad. La reconciliación periódica detecta hallazgos y la reparación explícita es auditada. No impone FK distribuidas.');
const o=node(s,'Oracle\nCliente, contrato y línea',75,190,330,120),api=node(s,'Consulta de expediente\nen la aplicación',475,190,330,120),m=node(s,'MongoDB\nHistorial técnico',875,190,330,120);
connect(s,o,api);connect(s,m,api,'left','right');
lines(s,['Filtros de periodo y ubicación · exportación CSV y PDF','Revisión periódica de referencias y reparación explícita','Disponibilidad de cinco conexiones y supervisión del servidor'],80,395,1120,29,78);

s=slide('Pruebas funcionales identificadas',
  `Las cohortes son ejecuciones históricas distintas; no sumar como casos únicos. Regresiones: evidencias/correcciones_rendimiento/verificacion/regresion_30 y regresion_60. Ensayo actual: ${D.rehearsal_evidence}. Recuperación: evidencias/correcciones_recuperacion/resultado.json. Una ejecución automatizada no acredita práctica oral del equipo ni clases.`);
table(s,[['Verificación','Resultado aprobado'],['Regresión con 30 por entidad','121 web y 21 escritorio'],['Regresión con 60 por entidad','122 web y 21 escritorio'],['Ensayo actual de navegador','7 recorridos generales y 8 de demostración'],['Recuperación privada','27 peticiones API y 14 denegaciones'],['Protocolo de recuperación','15 pruebas y fallo controlado']], [425,715],175,430,25);
text(s,'Copias temporales eliminadas y origen conservado',80,630,1110,37,26,true,teal);

s=slide('Rendimiento HTTP medido',
  'Fuente: evidencias/correcciones_rendimiento/resultado.json. Seis escenarios de al menos 300 segundos más 20 de calentamiento. Carga cerrada con pausa de 150 ms. Todas las metas p95 declaradas se cumplieron. Los 8248 conflictos esperados se separan de errores. No es saturación máxima ni capacidad de producción.');
const values=[['Por entidad','Usuarios','Peticiones','p95 acceso ms','p95 PDF ms','Errores']];
for(const cell of cells){const ops=Object.fromEntries(cell.operations.map(r=>[r.operation,r]));values.push([String(cell.records_per_entity),String(cell.users),String(cell.requests),ops.acceso.p95_ms.toFixed(2),ops.pdf.p95_ms.toFixed(2),String(cell.unexpected_errors)]);}
table(s,values,[170,145,220,215,215,175],175,390,22);
text(s,'99 885 peticiones · 0 errores inesperados',80,590,1110,45,30,true,teal);
text(s,'Cinco minutos por escenario; resultados de este equipo',80,642,1110,30,22,false,gray);

s=slide('Exportaciones y recuperación',
  `Exportación académica nativa actual: ${D.backup_path}; 12 tablas y 7 colecciones, sin identidades ni contraseñas. Respaldo privado: 19 tablas, 7 colecciones, configuración y código cifrados, excluido del paquete académico. Ambos se restauraron en los mismos motores locales. Oracle Data Pump: https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_DATAPUMP.html . MongoDB restore: https://www.mongodb.com/docs/database-tools/mongorestore/ .`);
const b1=node(s,'Corte estable',70,190,240,95),b2=node(s,'Dumps nativos',370,190,240,95),b3=node(s,'Restaurar copia',670,190,240,95),b4=node(s,'Comparar datos',970,190,240,95);connect(s,b1,b2);connect(s,b2,b3);connect(s,b3,b4);
lines(s,['900 registros de negocio más catálogos y auditoría','Igualdad de contenido, índices, reglas y validadores','Identidades y configuración solo en el respaldo cifrado','Sesiones anteriores invalidadas únicamente en la copia'],80,360,1120,29,70);

s=slide('Pendientes antes de presentar',
  'Fuente: PLAN_CORRECCIONES.md y evidencias/cierre_h08_h13. H08 se cerró para Jesús y H13 mediante tres recorridos con Narrador confirmados auditivamente por el titular, sin certificación WCAG. Fabrizio Castillo Jorge 202311375 está confirmado y tiene cuenta de operador sin administración, con cambio inicial todavía pendiente. H15 y las actividades académicas siguen pendientes.');
lines(s,['Primer ingreso de Fabrizio y cambio de clave inicial','Instalación y recuperación en un segundo equipo','Copia externa con la clave guardada por separado','Confirmar docente y sección','Ensayo oral y registro real de seguimiento'],75,175,1130,29,86);

s=slide('Demostración de 12 a 15 minutos',
  'Guion propuesto, sujeto al tiempo que indique el docente. Completar el acceso personal en privado antes de proyectar. Usar una copia de ensayo; no revelar contraseñas ni claves. Mostrar el certificado de recuperación en lugar de repetir una importación larga, salvo solicitud del docente. Acordar el reparto entre integrantes sin inventar aportes.');
lines(s,['1  Contexto, motores y modelos','2  Acceso personal, ficha y expediente','3  CRUD en Oracle y MongoDB con datos temporales','4  Consulta sin escritura, conflicto y auditoría','5  Consistencia, reportes y evidencia de recuperación'],75,175,1130,30,86);

if(pres.slides.items.length!==16)throw new Error('La presentación debe tener 16 diapositivas.');
for(const [i,sl] of pres.slides.items.entries()){
  const png=await pres.export({slide:sl,format:'png',scale:1});
  await fs.writeFile(path.join(tmp,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(tmp,'candidate.pptx');
await(await PresentationFile.exportPptx(pres)).save(candidate);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const finalPath=path.join(out,`Presentacion_Telecom_${team.edition}_v2.pptx`);
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath,
  pythonExecutable:python,integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit','--validate-bullet-geometry',...([9,12,13].flatMap(n=>['--require-native-table-slide',String(n)]))],
  requiredNativeTableOwnerSlides:[9,12,13],fontPolicy:{basis:'design',families:['Arial']},
  verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validacion_v2.json')});
await fs.writeFile(path.join(out,'presentacion_final.txt'),path.basename(finalPath),'utf8');
console.log(JSON.stringify(result));
