import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from 'file:///C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
process.env.RUNTIME_NODE_MODULES='C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const root=path.resolve('.'),out=path.join(root,'output/entrega'),tmp=path.join(root,'tmp/entrega/slides');
await fs.mkdir(tmp,{recursive:true});
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#13354B',teal='#087F7A',gray='#536975';
function text(s,t,x,y,w,h,size=28,bold=false,color=navy){
 const sh=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 sh.text=t;sh.text.style={fontSize:size,typeface:'Arial',bold,color,wrap:'square',autoFit:'none',insets:0};return sh;
}
function slide(title,notes=''){
 const s=pres.slides.add();s.background.fill='#FFFFFF';
 text(s,title,65,43,1150,pres.slides.items.length===1?160:100,pres.slides.items.length===1?56:44,true);text(s,String(pres.slides.items.length).padStart(2,'0'),1190,674,50,25,16,false,gray);
 s.speakerNotes.text=notes;return s;
}
function rows(s,items,x=75,y=190,w=1100,size=30,gap=88){items.forEach((t,i)=>text(s,t,x,y+i*gap,w,gap-12,size));}
function node(s,t,x,y,w=250,h=90){
 const n=s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:'#F3F8F8',line:{fill:teal,width:2}});
 n.text=t;n.text.style={fontSize:25,typeface:'Arial',color:navy,alignment:'center',verticalAlignment:'middle',insets:10,autoFit:'none'};return n;
}
function link(s,a,b,fromSide='right',toSide='left'){return s.shapes.connect(a,b,{kind:'elbow',fromSide,toSide,line:{fill:teal,width:2},tail:{type:'triangle',width:'sm',length:'sm'}})}
async function image(s,rel,x=420,y=163,w=800,h=480){s.images.add({blob:new Uint8Array(await fs.readFile(path.join(root,rel))),contentType:'image/png',alt:rel.split('/').at(-1),fit:'contain',position:{left:x,top:y,width:w,height:h}})}

let s=slide('Plataforma de operaciones\nde telecomunicaciones','Tema e del enunciado de Base de Datos II. Universidad Ricardo Palma. La portada completa se encuentra en el informe. Segundo integrante, docente y sección pendientes de confirmar.');
text(s,'Oracle y MongoDB',70,305,1050,80,48,false,teal);
text(s,'Jesús Cordova Cornejo\n202212095',72,440,1040,100,31);
text(s,'Universidad Ricardo Palma\nBase de Datos II 2026 2',72,590,1000,64,24,false,gray);

s=slide('Contexto del servicio móvil en Perú','Fuente: OSIPTEL, noticia publicada el 27 de febrero de 2026 sobre cierre de 2025. https://www.osiptel.gob.pe/portal-del-usuario/noticias/osiptel-cu%C3%A1ntas-l%C3%ADneas-m%C3%B3viles-hay-en-per%C3%BA-al-cierre-de-2025/ . Habilitación y tráfico son indicadores diferentes. Las cifras no corresponden al prototipo.');
text(s,'Más de 43 millones',75,190,1100,75,60,true,teal);text(s,'Líneas habilitadas al cierre de 2025',80,270,1100,50,29);
text(s,'38.2 millones',75,365,1100,75,60,true,teal);text(s,'Líneas con tráfico durante el último trimestre de 2025',80,445,1100,65,29);
text(s,'El proyecto utiliza 450 registros de negocio sintéticos.',80,570,1100,55,30,true);

s=slide('Procesos que administra el proyecto','Mapa conceptual de elaboración propia. Contexto técnico simplificado basado en ETSI TS 138 401 V17.5.0, https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/17.05.00_60/ts_138401v170500p.pdf . El sistema no implementa provisión, protocolos radio ni pagos bancarios.');
const a=node(s,'Contratación',75,200,330),b=node(s,'Prestación del servicio',475,200,330),c=node(s,'Atención',875,200,330);link(s,a,b);link(s,b,c);
text(s,'Cliente y plan\nContrato y línea\nPrecio y pagos',80,340,330,200,30);
text(s,'Estaciones y recursos\nConsumo y conexiones\nEventos de red',480,340,330,200,30);
text(s,'Solicitud\nDiagnóstico y acciones\nCierre y evidencia',880,340,330,200,30);
text(s,'Simulación administrativa con datos ficticios del contexto peruano',80,585,1110,55,27,false,gray);

s=slide('Distribución entre los motores','Oracle Data Integrity: https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-integrity.html . MongoDB Data Modeling: https://www.mongodb.com/docs/manual/data-modeling/ . Decisiones de diseño propias, sin comparación de rendimiento medida.');
text(s,'Oracle',80,175,500,60,40,true,teal);text(s,'MongoDB',690,175,500,60,40,true,teal);
text(s,'Identidad y condiciones pactadas\nRelaciones mediante claves\nImportes y restricciones\nInventario y atención',80,275,500,280,31);
text(s,'Registros técnicos por fecha\nMétricas y detalles anidados\nAcciones y evidencias\nValidadores e índices',690,275,500,280,31);
text(s,'Las referencias entre motores se validan en la aplicación.',80,590,1100,55,29,true);

s=slide('Modelo relacional de negocio','Nueve tablas de negocio. Relación contrato con línea: 1 a 0..1 por UNIQUE en LINEA.id_contrato. Las demás relaciones dibujadas son 1 a 0..N desde el padre. Campos y restricciones completos en Modelos_y_mapas.pdf y el informe. Fuente local scripts/modelo_telecom.py.');
const cl=node(s,'Cliente',70,180,220,75),ct=node(s,'Contrato',375,180,240,75),pl=node(s,'Plan',705,180,220,75);
link(s,cl,ct);link(s,pl,ct,'left','right');
const ln=node(s,'Línea',75,355,220,75),pg=node(s,'Pago',380,355,230,75),so=node(s,'Solicitud de\natención',75,535,220,90);
link(s,ct,ln,'bottom','top');link(s,ct,pg,'bottom','top');link(s,ln,so,'bottom','top');
const eb=node(s,'Estación base',990,180,220,75),an=node(s,'Antena',990,355,220,75),eq=node(s,'Equipo',990,535,220,75);
link(s,eb,an,'bottom','top');link(s,eb,eq,'right','right');
text(s,'9 tablas\n30 filas en cada una',400,520,480,100,31,true,teal);

s=slide('Modelo de documentos','Fuente local mongodb/modelo.json. Los identificadores son referencias lógicas hacia Oracle. MongoDB no verifica FK entre motores. Acciones y evidencias se embeben porque se consultan con el informe. https://www.mongodb.com/docs/manual/data-modeling/ .');
text(s,'Servicio',75,175,350,50,36,true,teal);text(s,'Red',475,175,350,50,36,true,teal);text(s,'Atención técnica',875,175,350,50,36,true,teal);
text(s,'consumos_servicio\nregistros_conexion\n\nid_linea y fecha\nCantidad con unidad',75,270,350,270,27);
text(s,'mediciones_senal\neventos_red\nlogs_tecnicos\n\nRecursos y métricas',475,270,350,270,27);
text(s,'reportes_incidencia\n\nDiagnóstico\nAcciones [documentos]\nEvidencias [documentos]',875,270,350,270,27);
text(s,'6 colecciones de negocio con 30 documentos cada una',80,605,1110,50,29,true);

s=slide('Arquitectura y dos interfaces','FastAPI y React para web. Tkinter y ttk para escritorio. Ambas utilizan las mismas bases. Fuente de la captura: evidencias/web/02-resumen.png. Los 13 archivos protegidos del escritorio conservan sus hashes iniciales.');
text(s,'React y TypeScript\nAPI con FastAPI\nOracle y MongoDB\n\nEscritorio conservado\nPython y Tkinter',70,210,330,360,28);
await image(s,'evidencias/web/02-resumen.png');

s=slide('Seguridad y acceso','Fuentes: configuración de cuentas, web_api/server.py y evidencias de pruebas. Las claves DPAPI no se incluyen en los entregables. El servicio es local y las cuentas web siguen compartidas.');
rows(s,['Operador con CRUD y lector con permisos de consulta','Autorización en la API y en cada base de datos','Sesión, cookie HttpOnly y protección CSRF','Credenciales locales fuera del código y del navegador','Auditoría agregable y consultable sin permisos de borrado'],75,180,1120,30,87);

s=slide('Auditoría y conflictos de edición','Fuente: web_api/changes.py y tests_web/test_changes.py. Imagen real evidencias/auditoria/01-conflicto-con-borrador.png. Auditoría y concurrencia se aplican a escrituras web. El escritorio conserva su comportamiento anterior.');
text(s,'Una versión leída\nDos escritores\nUn guardado\nUn conflicto\n\nEl borrador se conserva',70,200,330,360,30);
await image(s,'evidencias/auditoria/01-conflicto-con-borrador.png');

s=slide('Reportes y consulta integrada','Fuente: web_api/reports.py y evidencias/reportes/03-pagos-mensuales.png. Los pagos REGISTRADO cuentan como ingresos y los ANULADO se excluyen. Consumos se separan por unidad. Eventos admiten zona y estación.');
text(s,'Pagos y consumos\nSolicitudes y eventos\nFiltros por periodo\nCSV y PDF\n\nExpediente de línea',70,215,330,340,30);
await image(s,'evidencias/reportes/03-pagos-mensuales.png');

s=slide('Pruebas realizadas','Fuentes: evidencias/entrega_web.log, entrega_escritorio.log y resultados de navegador. 37 incluye 32 pruebas web y 5 de protección de respaldos. No se realizaron pruebas de rendimiento o carga.');
text(s,'37',80,180,220,110,88,true,teal);text(s,'Pruebas web y protección de respaldos aprobadas',335,210,850,110,34);
text(s,'11',80,360,220,110,88,true,teal);text(s,'Pruebas de escritorio y datos de Perú aprobadas',335,390,850,110,34);
text(s,'CRUD, permisos, validaciones, conflictos y reversión ante fallos',80,575,1110,65,29,true);

s=slide('Respaldo y restauración verificada','Fuentes: evidencias/respaldos/ultima_restauracion.json y RESPALDOS_Y_RESTAURACION.md. Data Pump y mongodump nativos. Restauraciones lógicamente aisladas en los mismos servidores. El paquete incluye 12 tablas y 7 colecciones porque añade geografía y auditoría.');
const f1=node(s,'Captura\nconsistente',70,200,240,105),f2=node(s,'Dumps\nnativos',370,200,240,105),f3=node(s,'Restauración\naislada',670,200,240,105),f4=node(s,'Comparación\ny SHA256',970,200,240,105);link(s,f1,f2);link(s,f2,f3);link(s,f3,f4);
rows(s,['450 registros de negocio más ubicaciones y auditoría','Datos completos, índices y reglas coinciden','Los datos y permisos del origen permanecen intactos'],80,400,1120,31,80);

s=slide('Límites y trabajo posterior','Se declaran límites reales, no funciones implementadas. No existen usuarios individuales, reconciliación periódica, sesiones persistentes, supervisión del proceso ni pruebas de carga. Fuente: informe, conclusiones.');
rows(s,['Usuarios individuales para atribución por persona','Reconciliación periódica entre Oracle y MongoDB','Sesiones persistentes y recuperación del servidor','Medición de rendimiento con más datos y usuarios','Completar datos académicos y ensayar con el equipo'],75,180,1130,31,88);

s=slide('Demostración y cierre','Guion sugerido de 12 a 15 minutos, ajustable al docente. Consulta primero, luego operador. Usar registros temporales y eliminarlos al terminar. No divulgar las claves en pantalla ni en la presentación. Completar segundo integrante, docente y sección antes de entregar.');
rows(s,['1  Consulta del servicio y su historial técnico','2  Alta y edición de un registro temporal','3  Rechazo de una escritura desde consulta','4  Conflicto entre pestañas y auditoría del cambio','5  Evidencia de la restauración y paquete de entrega'],75,180,1130,30,87);

for(const [i,sl] of pres.slides.items.entries()){
 const png=await pres.export({slide:sl,format:'png',scale:1});await fs.writeFile(path.join(tmp,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(tmp,'candidate.pptx');await(await PresentationFile.exportPptx(pres)).save(candidate);
const skill='C:/Users/Jesus/.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations';
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:path.join(out,'Presentacion_telecom_validada.pptx'),
 pythonExecutable:'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
 integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],fontPolicy:{basis:'design',families:['Arial']},
 explicitTotalSlideCount:14,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validacion_v2.json')});
console.log(JSON.stringify(result));

