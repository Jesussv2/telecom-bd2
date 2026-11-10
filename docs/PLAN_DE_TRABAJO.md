# Plan de trabajo: plataforma de operaciones de telecomunicaciones

Base de Datos II, 2026-2 · Universidad Ricardo Palma · Equipo de 2 integrantes

Actualización técnica v2: cuentas individuales, sesiones persistentes Oracle, revisión periódica con reparación auditada y medición de carga implementadas. Resultados y límites en `OPERACION_WEB.md`. Las fases de este documento conservan el plan original; los documentos académicos generados anteriormente son un corte previo a v2.

Versión inicial preparada el 3 de noviembre de 2026. Avance al 4 de noviembre: bases, interfaces, validaciones, ubicaciones, reportes, auditoría, concurrencia y respaldo/restauración implementados. Informe, presentación, modelos y paquete académico preparados en `output/entrega/` y `output/Entrega_BD2_Telecom.zip`; consultar `ENTREGA_ACADEMICA.md`. Faltan datos académicos del equipo, revisión conjunta, ensayo y seguimiento real en clases. Las fases siguientes conservan el plan original y sus criterios, no certifican que se hayan cumplido todos.

Fuente académica: `C:/Users/Jesus/Downloads/DB2_proyecto_enunciado 26-2.pdf`, páginas 1 a 3. El tema elegido es el literal e. Las cantidades de tablas y colecciones, el lenguaje, los campos, las horas y los casos de prueba siguientes son una propuesta del equipo; el PDF no fija esos detalles.

## 1. Objetivo, alcance y decisiones iniciales

Construir y demostrar una plataforma académica que gestione clientes, planes, líneas, contratos y pagos; administre infraestructura; y registre consumo, calidad de señal y acontecimientos de red. Utilizar Oracle para la información comercial y de infraestructura con relaciones e integridad referencial, y MongoDB para registros operativos y documentos técnicos con campos variables.

El resultado debe permitir explicar por qué se eligió cada motor, reproducir su creación, ejecutar CRUD en ambos, demostrar seguridad y entregar exportaciones utilizables.

**Alcance propuesto:** una empresa ficticia de telefonía móvil en Perú, planes pospago con paquetes de datos, llamadas y SMS, una línea por contrato, pagos registrados manualmente y telemetría simulada. Los importes se manejarán en soles. No se necesitan dispositivos físicos: los registros de red se generarán como datos de prueba identificados como sintéticos. La muestra peruana implementada se describe en `DATOS_PERU.md`.

**Reglas del escenario:** un cliente puede tener varios contratos; cada contrato corresponde a un plan y admite una línea; el precio pactado se conserva aunque cambie la tarifa del catálogo; una estación agrupa antenas y equipos; una solicitud de atención pertenece a una línea; sus informes técnicos pueden almacenarse en MongoDB. La asociación de una línea a una antena se observa en sus registros de conexión, porque puede cambiar.

**Límites de esta versión:** facturación tributaria, pasarelas de pago, portabilidad, cálculo real de cobertura y conexiones a una red comercial quedan fuera del prototipo. Una ampliación se evaluará después de cumplir la rúbrica.

## 2. Correspondencia con la rúbrica del PDF

- **R1. Tema y grupo — sin puntaje separado:** documentar el tema e y los nombres de dos integrantes. Evidencia: portada y alcance.
- **R2. Contexto — 3 puntos, página 2:** investigar el funcionamiento del sistema, explicarlo detalladamente con imágenes o mapas conceptuales y justificar qué información se almacenará en Oracle y MongoDB. Evidencia: capítulo de contexto, fuentes y mapa de procesos.
- **R3. Modelado — 4 puntos, páginas 2 y 3:** Oracle con diagrama entidad-relación, tablas, campos, claves, restricciones y seguridad. MongoDB con diagrama de documentos, colecciones, documentos, campos, índices y seguridad. Evidencia: dos diagramas, diccionarios de datos y diseño de permisos.
- **R4. Implementación — 4 puntos, página 3:** crear las bases en Oracle y MongoDB, cargar datos de muestra y exportarlas. El PDF pide al menos 30 registros en cada uno, con redacción ambigua. Se planifican al menos 30 filas por tabla y 30 documentos por colección. Evidencia: scripts, conteos y archivos exportados.
- **R5. Pruebas y simulación — 5 puntos, página 3:** demostrar conexión y CRUD en ambas bases mediante consolas o aplicaciones, además de la configuración de seguridad. Evidencia: guion reproducible, resultados y capturas de operaciones permitidas y denegadas.
- **R6. Interfaz — 2 puntos, página 3:** implementar una interfaz en el lenguaje elegido para ejecutar CRUD y simular el sistema. Evidencia: código ejecutable, instrucciones y demostración.
- **R7. Seguimiento — 2 puntos, página 3:** responder preguntas de avance en las clases restantes. Evidencia propuesta: bitácora por clase y explicación de ambos integrantes.
- **R8. Exposición y entrega — sin puntaje adicional indicado:** presentar en la semana 15 y subir los productos solicitados por el aula virtual.

**Total de la rúbrica: 20 puntos.** El alcance propuesto conserva todos los rubros, incluida la interfaz.

## 3. Ambigüedades y supuestos de planificación

- **Investigación:** el punto 1 pide definir un caso; el punto 2 menciona investigar cada uno de los sistemas propuestos. Confirmar con el docente si basta el caso elegido. Avanzar con la investigación detallada de telecomunicaciones.
- **Cantidad de datos:** confirmar la interpretación de “cada tabla o documento”. La base del plan es 30 filas por tabla y 30 documentos por colección, con registros adicionales para pruebas de eliminación.
- **Interfaz:** aunque la lista de entregables añade “si es que se hizo”, el apartado 6 asigna 2 puntos. Se incluye en el trabajo previsto.
- **Calendario:** el PDF indica semana 15, pero no fecha ni duración de la exposición. Se proponen cuatro semanas de ejecución previas y un ensayo de 10 minutos, ajustable al tiempo asignado.
- **Herramientas:** comprobar en la primera sesión la versión de Oracle del laboratorio, el acceso para crear usuarios, la disponibilidad de MongoDB y las herramientas de exportación. Registrar versiones realmente utilizadas.
- **Carga académica:** las 96 horas-persona estimadas son una reserva de planificación, no una exigencia del PDF ni una garantía. Reestimar al terminar el diseño.

## 4. Organización del equipo y cronograma

**Integrante A:** responsable principal del modelo y scripts Oracle, módulo comercial de la interfaz, permisos Oracle y exportación/restauración Oracle.

**Integrante B:** responsable principal del modelo y scripts MongoDB, módulo de monitoreo de la interfaz, permisos MongoDB y exportación/restauración MongoDB.

**Ambos:** investigación, reglas de negocio, contrato de identificadores, integración, revisión cruzada, informe, diapositivas, pruebas finales y exposición. Cada integrante debe poder ejecutar y explicar el trabajo del otro.

**S1 a S4 son semanas relativas de trabajo, no semanas oficiales del curso.** Reservar aproximadamente 12 horas por integrante cada semana: 48 horas por integrante, 96 horas-persona en total. Reservar las últimas 48 horas anteriores a la exposición para contingencias y ensayo; procurar terminar los cambios antes.

### F0. Alcance e investigación — S1 — 8 horas-persona

- Responsables: ambos. Dependencia: tema elegido.
- Revisar requisitos y dudas; delimitar el caso; describir actores, procesos y reglas; reunir de 3 a 5 fuentes primarias pertinentes y registrar autor, fecha, enlace y consulta.
- Investigar contratación, asignación de líneas, registro de pagos, atención al cliente, estaciones/antenas y monitoreo. Consultar documentación de operadores, organismos del sector y fabricantes; citar las imágenes utilizadas.
- Crear un mapa conceptual y un flujo de atención de una incidencia; justificar la distribución de datos por integridad, forma del documento y consultas esperadas.
- Salida: alcance, contexto inicial, bibliografía y mapa de procesos. Cierre: todos los conceptos del tema tienen destino y justificación.

### F1. Diseño de ambas bases — S1 — 16 horas-persona

- A diseña Oracle; B diseña MongoDB; revisión cruzada obligatoria. Dependencia: F0.
- Definir entidades, cardinalidades, campos, tipos, claves, restricciones, documentos anidados, índices y permisos. Acordar identificadores compartidos y reglas para referencias externas.
- Diseñar las pantallas y escribir los casos de prueba antes de programar.
- Salida: ER, modelo documental, diccionarios y lista de validaciones. Cierre: cada campo y relación tiene propósito y las consultas principales pueden resolverse.

### F2. Creación y datos de muestra — S2 — 20 horas-persona

- A implementa Oracle; B implementa MongoDB. Dependencia: F1.
- Crear scripts numerados; cargar padres antes que hijos; generar datos sintéticos reproducibles; crear validadores e índices y ejecutar conteos.
- Probar conexión desde las consolas y desde Python en esta fase para detectar incompatibilidades temprano.
- Salida: 9 tablas y 6 colecciones propuestas con al menos 30 registros cada una. Cierre: ejecución en entorno vacío, datos válidos y referencias coherentes.

### F3. Seguridad y primer ensayo de exportación — S2/S3 — 12 horas-persona

- A configura Oracle; B configura MongoDB. Dependencia: F2; puede avanzar mientras se desarrolla la interfaz.
- Crear cuentas de administración, operación y lectura; probar acciones permitidas y rechazadas; externalizar credenciales; ensayar exportar y restaurar ambos motores.
- Salida: scripts de seguridad, primeras exportaciones y evidencia de restauración. Cierre: el lector no modifica datos y la aplicación funciona con la cuenta operativa.

### F4. Interfaz e integración — S3/S4 — 20 horas-persona

- A implementa formularios comerciales e infraestructura; B implementa monitoreo y consultas documentales. Ambos integran. Dependencias: F2, credenciales operativas de F3.
- Construir formularios, listados, filtros, validaciones, edición y eliminación controlada. Integrar consultas por identificadores y mensajes de error.
- Salida: aplicación funcional con cuatro módulos. Cierre: CRUD verificable en ambos motores y una consulta que combine información Oracle con registros MongoDB.

### F5. Pruebas, correcciones e informe — S4 — 12 horas-persona

- Responsables: ambos, intercambiando el componente que revisan. Dependencias: F3 y F4.
- Ejecutar los casos de la sección 12, registrar resultados reales, corregir fallos, capturar evidencias y completar el informe. Volver a ejecutar los casos afectados por cada corrección.
- Salida: resultados de pruebas, informe y manual. Cierre: casos críticos aprobados y sin referencias huérfanas.

### F6. Entrega y ensayo — S4 / antes de semana 15 — 8 horas-persona

- Responsables: ambos. Dependencia: F5.
- Generar exportaciones finales con escrituras pausadas; verificar la restauración final; completar diapositivas; ensayar en el equipo de exposición y revisar el archivo de entrega.
- Salida: paquete final y presentación. Cierre: una copia limpia se instala siguiendo el README y ambos integrantes explican el proyecto.

**Distribución semanal propuesta:** S1 = F0 + F1 (24 h-persona); S2 = F2 + primeras 4 h de F3 (24); S3 = últimas 8 h de F3 + primeras 16 h de F4 (24); S4 = últimas 4 h de F4 + F5 + F6 (24).

**Seguimiento por clase:** registrar fecha, objetivo, responsable, avance comprobable, evidencia, dificultad y siguiente paso. Preparar una explicación breve de las decisiones tomadas. Esta actividad empieza en S1 y continúa en todas las clases restantes.

## 5. Distribución de todos los datos del tema

- **Clientes → Oracle / CLIENTE:** identidad y contacto, con unicidad del documento.
- **Planes contratados → Oracle / PLAN_SERVICIO y CONTRATO:** catálogo de servicios y condiciones pactadas por cliente.
- **Líneas telefónicas → Oracle / LINEA:** número único y vinculación con contrato.
- **Contratos → Oracle / CONTRATO:** relación con cliente y plan, fechas y estado.
- **Pagos → Oracle / PAGO:** importe, período, operación y contrato asociado.
- **Antenas → Oracle / ANTENA:** inventario y pertenencia a estación base.
- **Estaciones base → Oracle / ESTACION_BASE:** código, ubicación y estado operativo registrado.
- **Equipos instalados → Oracle / EQUIPO:** inventario por estación, serie y fecha de instalación.
- **Solicitudes de atención → Oracle / SOLICITUD_ATENCION:** línea afectada, prioridad, estado y fechas.
- **Consumo de servicios → MongoDB / consumos_servicio:** eventos por línea con medidas dependientes del servicio.
- **Calidad de señal → MongoDB / mediciones_senal:** mediciones fechadas por antena y tecnología.
- **Registros de conexión → MongoDB / registros_conexion:** sesiones de línea y antena, duración y resultado.
- **Eventos de red → MongoDB / eventos_red:** tipo, severidad, recurso y detalle variable.
- **Fallos de antenas → MongoDB / eventos_red:** variante con tipo FALLO_ANTENA e id_antena obligatorio.
- **Logs técnicos → MongoDB / logs_tecnicos:** mensajes y contexto por equipo.
- **Reportes de incidencias → MongoDB / reportes_incidencia:** diagnóstico, acciones y evidencias de una solicitud.

Esta separación es una decisión de diseño. MongoDB no se elige por imposibilidad de representar estos datos en SQL; se justifica por sus documentos variables y patrones de consulta. Oracle centraliza las relaciones comerciales y los catálogos para evitar duplicar la información maestra.

## 6. Especificación propuesta de Oracle

Esquema de trabajo: TELECOM_OWNER. Convenciones: PK = clave primaria; FK = clave foránea; UQ = único; NN = obligatorio. Todos los identificadores serán NUMBER(10), enteros positivos. Usar columnas identity si la versión lo permite o secuencias compatibles con el laboratorio. Los identificadores se mantienen al exportar y restaurar.

Los campos siguientes son obligatorios salvo los marcados como opcionales. Declarar NN explícitamente: una restricción CHECK por sí sola no sustituye la obligatoriedad. Cada tabla tendrá su PK e índices apropiados para las relaciones y búsquedas.

### O1. CLIENTE

- id_cliente NUMBER(10), PK; tipo_documento VARCHAR2(10); numero_documento VARCHAR2(20); nombre VARCHAR2(150); correo VARCHAR2(150), opcional; telefono_contacto VARCHAR2(20), opcional; fecha_registro TIMESTAMP; estado VARCHAR2(12).
- UQ(tipo_documento, numero_documento). Estados: ACTIVO, INACTIVO. El teléfono y documento se guardan como texto. Definir tipos de documento y validación según el escenario ficticio, sin utilizar datos personales reales.

### O2. PLAN_SERVICIO

- id_plan NUMBER(10), PK; codigo VARCHAR2(20), UQ; nombre VARCHAR2(100); cargo_mensual NUMBER(10,2); datos_mb NUMBER(12); minutos NUMBER(8); sms NUMBER(8); estado VARCHAR2(12).
- Cargo mayor que cero; cantidades enteras no negativas; estados ACTIVO, INACTIVO. Las 30 variantes sintéticas del catálogo podrán diferir en cuota o paquetes; documentar su carácter académico.

### O3. CONTRATO

- id_contrato NUMBER(10), PK; codigo VARCHAR2(25), UQ; id_cliente NUMBER(10), FK a CLIENTE; id_plan NUMBER(10), FK a PLAN_SERVICIO; fecha_inicio DATE; fecha_fin DATE, opcional; precio_pactado NUMBER(10,2); estado VARCHAR2(12).
- Precio mayor que cero; fecha_fin nula o mayor/igual que fecha_inicio. Estados: ACTIVO, SUSPENDIDO, CANCELADO. En el alta, cliente y plan deben estar activos; validación de negocio en la aplicación.

### O4. LINEA

- id_linea NUMBER(10), PK; id_contrato NUMBER(10), FK y UQ; numero VARCHAR2(20), UQ; iccid VARCHAR2(25), UQ; fecha_activacion TIMESTAMP; estado VARCHAR2(12).
- Estados: ACTIVA, SUSPENDIDA, BAJA. La restricción UQ(id_contrato) permite como máximo una línea por contrato. El proceso de alta debe crear contrato y línea en una transacción para los contratos activados.

### O5. PAGO

- id_pago NUMBER(10), PK; id_contrato NUMBER(10), FK; numero_operacion VARCHAR2(40), UQ; fecha_pago TIMESTAMP; periodo VARCHAR2(7); monto NUMBER(10,2); medio VARCHAR2(20); estado VARCHAR2(12).
- Monto mayor que cero; período validado como YYYY-MM; medios EFECTIVO, TRANSFERENCIA, TARJETA; estados REGISTRADO, ANULADO. Se permiten pagos parciales múltiples por período. No se calcula deuda ni se emiten comprobantes tributarios en esta versión.

### O6. ESTACION_BASE

- id_estacion NUMBER(10), PK; codigo VARCHAR2(20), UQ; nombre VARCHAR2(100); distrito VARCHAR2(80); direccion VARCHAR2(180); latitud NUMBER(9,6); longitud NUMBER(9,6); estado VARCHAR2(15).
- Latitud entre -90 y 90; longitud entre -180 y 180. Estados: OPERATIVA, MANTENIMIENTO, INACTIVA.

### O7. ANTENA

- id_antena NUMBER(10), PK; id_estacion NUMBER(10), FK; codigo VARCHAR2(25), UQ; tecnologia VARCHAR2(10); banda_mhz NUMBER(8,2); azimut NUMBER(5,2); estado VARCHAR2(15).
- Tecnologías del prototipo: 4G, 5G. Banda mayor que cero; azimut mayor/igual que 0 y menor que 360. Estados: OPERATIVA, MANTENIMIENTO, FALLA, INACTIVA.

### O8. EQUIPO

- id_equipo NUMBER(10), PK; id_estacion NUMBER(10), FK; numero_serie VARCHAR2(60), UQ; tipo VARCHAR2(40); fabricante VARCHAR2(80); modelo VARCHAR2(80); fecha_instalacion DATE; estado VARCHAR2(15).
- Tipos del prototipo: ROUTER, SWITCH, RADIO, ENERGIA. Estados: OPERATIVO, MANTENIMIENTO, FALLA, RETIRADO. La ubicación es la estación; no se presume una asociación exclusiva equipo-antena.

### O9. SOLICITUD_ATENCION

- id_solicitud NUMBER(10), PK; codigo VARCHAR2(25), UQ; id_linea NUMBER(10), FK; categoria VARCHAR2(30); descripcion VARCHAR2(1000); prioridad VARCHAR2(10); estado VARCHAR2(15); fecha_apertura TIMESTAMP; fecha_cierre TIMESTAMP, opcional.
- Categorías: SEÑAL, CONEXION, CONSUMO, PAGO, OTRO. Prioridad: BAJA, MEDIA, ALTA. Estados: ABIERTA, EN_PROCESO, CERRADA. Cierre posterior/igual a apertura; una solicitud cerrada requiere fecha_cierre y una abierta/en proceso no debe tenerla.

### Relaciones y comprobaciones de diseño

- CLIENTE 1:N CONTRATO; PLAN_SERVICIO 1:N CONTRATO; CONTRATO 1:0..1 LINEA; CONTRATO 1:N PAGO; LINEA 1:N SOLICITUD_ATENCION; ESTACION_BASE 1:N ANTENA y 1:N EQUIPO.
- Cada hijo tiene exactamente un padre; un padre puede existir sin hijos. La regla adicional “contrato activado con línea” se verifica en el flujo de la aplicación.
- Documentar normalización hasta tercera forma normal y la razón para conservar precio_pactado como dato histórico del contrato.
- Crear índices sobre FK que aún no estén cubiertas por otro índice apropiado. Priorizar búsquedas por documento, número de línea, código de solicitud, pagos por contrato/fecha y solicitudes por línea/estado.
- Prohibir borrados de padres referenciados; usar estados para bajas de negocio. Demostrar DELETE físico con registros de prueba sin dependencias, además de la baja lógica.
- Entregar ER legible con cardinalidades y un diccionario que indique tipo, longitud, nulabilidad, valores permitidos, valor por defecto, PK, FK y UQ. Completar defaults en el diseño físico antes de codificar.

## 7. Especificación propuesta de MongoDB

Base: telecom_operaciones. Colecciones ordinarias para facilitar la práctica de CRUD. Cada documento tendrá _id de tipo ObjectId, version_esquema de tipo entero con valor 1 y los campos definidos para su colección. Las fechas de eventos serán BSON Date en UTC; la interfaz las mostrará en America/Lima. Los identificadores Oracle se guardarán como enteros positivos compatibles con NUMBER(10), admitiendo BSON int/long en el validador.

Aplicar validadores con tipos, campos obligatorios, enumeraciones y rangos. MongoDB permite validación de esquema; el modelo flexible no implica aceptar datos incoherentes. Referencia: [validación de esquema de MongoDB](https://www.mongodb.com/docs/manual/core/schema-validation/).

### M1. consumos_servicio

- Campos: id_linea entero obligatorio; fecha Date; servicio texto DATOS/VOZ/SMS; cantidad numérica no negativa; unidad texto MB/MIN/SMS; origen texto; detalle objeto opcional.
- Regla: DATOS se mide en MB, VOZ en MIN y SMS en cantidad entera. detalle contiene atributos específicos del servicio, sin replicar el contrato completo.
- Índice propuesto: {id_linea: 1, fecha: -1}. Consulta: consumo de una línea durante un período. Agregación: total por servicio y mes.

### M2. mediciones_senal

- Campos: id_antena entero; fecha Date; tecnologia texto 4G/5G; metricas objeto con rsrp_dbm, rsrq_db y sinr_db numéricos; ubicacion objeto opcional con latitud y longitud numéricas.
- Validar coordenadas si existen. Los rangos técnicos y umbrales de alerta se documentarán según tecnología y fuente; no presentarlos como normas reales sin sustento.
- Índice: {id_antena: 1, fecha: -1}. Consulta: evolución de la señal por antena y rango de fechas.

### M3. registros_conexion

- Campos: id_linea entero; id_antena entero; inicio Date; fin Date opcional; tecnologia texto; resultado texto EXITOSA/FALLIDA/INTERRUMPIDA; motivo texto opcional; ip_asignada texto opcional.
- Regla: fin no anterior a inicio; motivo obligatorio en resultados fallidos. Usar valores de red ficticios de documentación en las muestras.
- Índices: {id_linea: 1, inicio: -1} y {id_antena: 1, inicio: -1}. Consulta: conexiones e interrupciones de una línea o antena.

### M4. eventos_red

- Campos: fecha Date; tipo texto FALLO_ANTENA/RECUPERACION/MANTENIMIENTO/ALARMA; severidad texto BAJA/MEDIA/ALTA/CRITICA; id_estacion entero; id_antena entero opcional; id_equipo entero opcional; descripcion texto; detalle objeto.
- Regla: id_antena obligatorio para FALLO_ANTENA; si se informa antena o equipo, debe pertenecer a la estación indicada. detalle admite causa, duración estimada u otros atributos según el evento.
- Índices: {id_antena: 1, fecha: -1} y {severidad: 1, fecha: -1}. Consulta: fallos de antena e incidentes críticos recientes.

### M5. logs_tecnicos

- Campos: id_equipo entero; fecha Date; nivel texto INFO/WARN/ERROR; componente texto; mensaje texto; contexto objeto opcional; correlacion texto opcional.
- Regla: mensaje obligatorio; contexto puede variar entre router, radio u otro equipo. Los logs de ejemplo no incluirán credenciales.
- Índice: {id_equipo: 1, fecha: -1}. Consulta: mensajes de un equipo durante una incidencia.

### M6. reportes_incidencia

- Campos: id_solicitud entero; fecha Date; diagnostico texto; acciones arreglo de objetos {fecha Date, descripcion texto, autor texto}; evidencias arreglo de objetos {nombre texto, ruta texto, tipo texto}; recursos objeto opcional con listas de id_antena e id_equipo.
- Una solicitud puede tener varios reportes. Los arreglos reúnen el contenido de un reporte; los nuevos seguimientos extensos serán nuevos documentos para evitar crecimiento ilimitado.
- Índice: {id_solicitud: 1, fecha: -1}. Consulta: informes técnicos de una solicitud, ordenados por fecha. Las rutas de evidencias serán relativas al paquete del proyecto; entregar también los archivos referenciados.

### Modelo documental e índices

- Dibujar una colección por bloque, con tipos, campos obligatorios, objetos y arreglos anidados. Mostrar referencias lógicas a Oracle con línea discontinua y la leyenda “validada por la aplicación”.
- Anexar un documento representativo de cada colección y, para eventos_red, ejemplos de FALLO_ANTENA y MANTENIMIENTO que evidencien variaciones de detalle.
- Mantener los índices asociados a consultas reales; mostrar getIndexes() y una consulta con explain. Con muestras pequeñas, no prometer mejoras de tiempo y explicar si el optimizador elige un escaneo.
- Los índices compuestos dependen del orden de sus campos; las propuestas siguen las búsquedas por recurso y fecha. Referencia: [tipos de índices de MongoDB](https://www.mongodb.com/docs/manual/core/indexes/index-types/).

## 8. Integración y consistencia entre motores

Oracle será la fuente de verdad de clientes, líneas, solicitudes e infraestructura. MongoDB guardará sus identificadores sin replicar nombres, pagos o contratos completos. No existe una FK automática entre los dos motores en esta propuesta.

- Antes de crear o modificar una referencia en MongoDB, la aplicación consultará Oracle y comprobará existencia, estado y pertenencia cuando corresponda.
- Los scripts de carga y las pruebas por consola tendrán sus propias verificaciones de referencias, porque omiten la validación de la interfaz.
- Evitar eliminaciones físicas de maestros con documentos asociados. La baja de negocio cambia el estado; los DELETE de demostración usarán registros aislados. Añadir un verificador de referencias al paquete de pruebas.
- Crear primero la solicitud Oracle y después su reporte MongoDB. Si falla el segundo paso, conservar la solicitud, informar que el reporte no se guardó y permitir reintento; no mostrar éxito total. Reutilizar un _id preasignado para no duplicar el reporte al reintentar.
- La creación de contrato y línea sí se resolverá dentro de una transacción Oracle. No prometer una transacción distribuida automática Oracle-MongoDB.
- Una consulta integrada mostrará cliente y línea desde Oracle, y consumo, conexiones y reportes desde MongoDB usando los identificadores acordados.
- Para consistencia de las exportaciones académicas, detener escrituras en la aplicación y consolas mientras se generan ambos archivos. Conservar IDs, conteos y fecha de corte en un manifiesto.

## 9. Entorno e interfaz propuestos

**Elección inicial:** aplicación de escritorio en Python con Tkinter, conexión Oracle mediante python-oracledb y conexión MongoDB mediante PyMongo. Es una propuesta para un prototipo local de dos integrantes; el PDF permite elegir lenguaje. Usar la versión de Oracle disponible en el laboratorio y fijar versiones compatibles de Python, controladores y MongoDB tras la primera prueba de conexión.

Tkinter proporciona la interfaz gráfica estándar de Python; python-oracledb dispone de modo Thin, que conecta sin bibliotecas Oracle Client cuando el entorno es compatible; PyMongo es el controlador oficial de MongoDB para Python. Referencias: [Tkinter](https://docs.python.org/3/library/tkinter.html), [conexión python-oracledb](https://python-oracledb.readthedocs.io/en/stable/user_guide/connection_handling.html), [PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/).

- **Módulo 1. Clientes y servicios:** formularios CRUD de clientes, planes, contratos y líneas. Alta de contrato/línea transaccional y búsqueda por número/documento.
- **Módulo 2. Pagos y atención:** CRUD de pagos y solicitudes; filtros por contrato, período, prioridad y estado; anulación de pago y cierre de solicitud.
- **Módulo 3. Infraestructura:** CRUD de estaciones, antenas y equipos; listados por estación y estado; validación de códigos y series.
- **Módulo 4. Monitoreo:** consulta filtrada y CRUD de prueba en las seis colecciones; formularios por tipo con campos requeridos; vista integrada de línea e incidencia. Las modificaciones/eliminaciones de telemetría corresponden a datos sintéticos de laboratorio.
- **Comportamiento común:** formularios legibles, mensajes de validación, confirmación de eliminación, manejo de conexión caída, actualización del listado después de guardar y visualización consistente de fechas/unidades.
- **Capas:** interfaz, servicios de negocio, acceso Oracle, acceso MongoDB y configuración. Consultas SQL parametrizadas y filtros MongoDB construidos con campos y tipos permitidos.
- **Configuración:** variables de entorno o archivo local excluido de la entrega; .env.example sin secretos; instrucciones para host, puerto, servicio Oracle, URI MongoDB y base de autenticación.
- **Prueba de aceptación:** desde una copia limpia se inicia la aplicación, conecta a ambos motores, ejecuta CRUD y distingue operaciones permitidas para operador y lector. Un selector visual de rol por sí solo no equivale a autorización de base de datos.

## 10. Seguridad que se implementará y demostrará

**Oracle:** separar propietario del esquema, cuenta operativa y cuenta de lectura. El administrador crea los usuarios y asigna los privilegios necesarios; el operador obtiene CREATE SESSION y permisos SELECT/INSERT/UPDATE/DELETE sobre objetos concretos; el lector obtiene CREATE SESSION y SELECT sobre los objetos requeridos. La aplicación no debe depender de una cuenta administrativa. Registrar GRANT/REVOKE y probar que la cuenta operativa no crea ni elimina tablas.

**MongoDB:** activar el control de acceso en el despliegue local; separar administración de usuarios, cuenta de aplicación y lector. Para la cuenta operativa, preferir un rol personalizado con find/insert/update/remove sobre las seis colecciones, dejando creación de colecciones, índices y usuarios al administrador. El rol read de la base sirve para lectura. Mostrar los permisos efectivos, no contraseñas. MongoDB permite roles personalizados y requiere habilitar la autorización en instalaciones autogestionadas. Referencia: [control de acceso de MongoDB](https://www.mongodb.com/docs/manual/core/authorization/).

**Demostraciones:** credencial incorrecta rechazada; operador realiza CRUD; lector consulta, pero INSERT/UPDATE/DELETE fallan; operador no puede administrar usuarios ni destruir esquemas/colecciones. Probar estas restricciones directamente en cada motor.

**Configuración complementaria:** datos personales ficticios, credenciales fuera del código y de capturas, conexiones locales para el laboratorio o acceso de red restringido al entorno acordado. Si se conectan remotamente, documentar transporte cifrado y configuración usada. El informe debe explicar lo que realmente se implementó.

## 11. Datos de muestra, exportación y restauración

**Volumen mínimo propuesto:** 9 tablas × 30 filas = 270 filas Oracle; 6 colecciones × 30 documentos = 180 documentos MongoDB; total mínimo = 450 registros. Esta es una interpretación conservadora del PDF, pendiente de aclaración docente. Agregar registros temporales para las pruebas y conservar el mínimo final.

- Cargar primero clientes, planes y estaciones; después contratos, antenas y equipos; después líneas y pagos; después solicitudes; finalmente MongoDB.
- Utilizar generador con semilla fija o scripts deterministas. Mantener identificadores estables y evitar duplicados al repetir la preparación de un entorno vacío.
- Incluir varios contratos por cliente, diferentes estados y períodos, conexiones exitosas y fallidas, señal variable, fallos y recuperaciones, logs de varios niveles y reportes con acciones/evidencias.
- Los datos inválidos de pruebas negativas se insertarán de forma controlada para comprobar rechazo; no formarán parte del conjunto final.
- Guardar COUNT(*) de cada tabla y countDocuments({}) de cada colección; comprobar claves únicas, referencias, fechas y unidades antes de exportar y después de restaurar.

**Oracle:** planificar exportación del esquema con Data Pump (expdp), conservando dump y log; restaurar con impdp en un esquema o entorno de verificación. Comprobar con anticipación directorio del servidor y permisos disponibles. Data Pump escribe en el servidor de base de datos; el administrador debe preparar el objeto DIRECTORY cuando corresponda. Adjuntar además scripts de estructura, datos y seguridad. Referencia: [Oracle Data Pump](https://docs.oracle.com/en/database/oracle/oracle-database/19/sutil/oracle-data-pump-overview.html).

**MongoDB:** generar un archivo con mongodump y restaurarlo con mongorestore en una base de verificación. El volcado incluye documentos, metadatos e índices; mantener también los scripts de validadores y usuarios/roles para reconstruir la configuración sin depender de exportar credenciales. Referencia: [mongodump y mongorestore](https://www.mongodb.com/docs/database-tools/mongodump/).

**Criterio de cierre:** restauración sin errores relevantes, conteos iguales al manifiesto, índices/restricciones/validadores presentes, permisos reconstruidos y consultas integradas correctas. Si el entorno no permite el formato previsto, acordar con el docente un formato exportable aceptado antes de la entrega; conservar siempre una ruta reproducible de reconstrucción.

## 12. Plan de pruebas y evidencias

Registrar cada ejecución con ID, requisito cubierto, motor/módulo, preparación, pasos, resultado esperado, resultado obtenido, estado, responsable y archivo de evidencia. Los siguientes son casos planificados, todavía no ejecutados.

- **T01 / R4-R5 / conexiones:** conectarse a Oracle y MongoDB con operador; consultar identidad de sesión/base y una muestra. Esperado: acceso a las bases correctas; credenciales incorrectas rechazadas.
- **T02 / R5 / CRUD Oracle:** para cada una de las 9 tablas, insertar un registro temporal, consultarlo, modificar un campo permitido y eliminarlo en orden compatible con sus relaciones. Esperado: cambios persistentes y borrado verificado. Capturar antes/después y COMMIT; demostrar ROLLBACK en un caso controlado.
- **T03 / R3-R5 / integridad Oracle:** intentar documento/número/serie duplicados, FK inexistente, monto negativo y cierre anterior a apertura. Esperado: restricciones o validaciones definidas rechazan cada caso sin alterar los registros válidos.
- **T04 / R5 / CRUD MongoDB:** para cada una de las 6 colecciones, ejecutar insertOne, find, updateOne y deleteOne sobre documentos temporales. Esperado: consulta por _id confirma cada resultado; no afectan el mínimo de muestra.
- **T05 / R3-R5 / validación documental:** enviar fecha como texto, cantidad negativa, servicio/unidad incompatibles y FALLO_ANTENA sin id_antena. Esperado: rechazo según el validador o la regla de negocio documentada.
- **T06 / R3-R5 / índices:** consultar por línea/antena y fecha; mostrar índices definidos y plan de ejecución. Esperado: índices coinciden con el diseño y se interpreta el plan sin exigir un tiempo artificial con 30 documentos.
- **T07 / R3-R5 / permisos:** lector consulta y no modifica en ambos motores; operador realiza DML, pero no administra usuarios ni borra objetos de esquema. Esperado: errores de autorización en las acciones prohibidas.
- **T08 / R5-R6 / referencias entre bases:** crear registro MongoDB con ID Oracle válido e intentar otro inexistente; intentar dar de baja/borrar un maestro con dependencias. Esperado: validación, conservación de integridad y verificador sin huérfanos.
- **T09 / R5-R6 / proceso integrado:** crear cliente, contrato/línea, pago y solicitud; asociar conexiones, consumo e informe técnico; consultar expediente integrado. Esperado: IDs y datos corresponden al mismo caso.
- **T10 / R5-R6 / fallo parcial:** interrumpir de manera controlada la conexión MongoDB al registrar un reporte. Esperado: la solicitud Oracle se conserva, se informa el fallo y el reintento no duplica el reporte.
- **T11 / R4 / carga mínima:** revisar todas las tablas y colecciones después del CRUD. Esperado: cada conteo es al menos 30, con registros coherentes.
- **T12 / R4 / restauración:** importar ambas exportaciones en destino de verificación y ejecutar conteos/consultas. Esperado: correspondencia con manifiesto y conservación de identificadores, relaciones e índices.
- **T13 / R6 / interfaz:** ejecutar alta, consulta, modificación y eliminación controlada; probar campos obligatorios, filtros y conexión caída. Esperado: comportamiento comprensible y escrituras verificadas directamente en la base.
- **T14 / R7-R8 / reproducción y exposición:** el integrante que no escribió un componente sigue sus instrucciones desde una copia limpia y explica su diseño. Esperado: procedimiento suficiente, sin depender de ajustes no documentados.

**Evidencias sugeridas:** E01_contexto, E02_ER, E03_documentos, E04_conteos, E05_CRUD_oracle, E06_CRUD_mongo, E07_seguridad, E08_interfaz, E09_exportacion_restauracion y E10_seguimiento. Cada captura debe tener pie con acción, resultado y relación con la rúbrica.

## 13. Informe y presentación

**Índice propuesto del informe:** portada e integrantes; objetivo y alcance; investigación/contexto con fuentes e imágenes; reglas de negocio; justificación Oracle/MongoDB; diseño relacional y diccionario; diseño documental e índices; entorno e implementación; datos de muestra; seguridad; conexión/CRUD y resultados de pruebas; interfaz e integración; exportación/restauración; conclusiones y limitaciones; bibliografía y anexos con scripts/evidencias.

Escribir contexto y decisiones desde S1, diseños en S1/S2 y evidencias conforme se ejecutan. Las conclusiones se redactarán a partir de resultados reales. No presentar capturas de diseño como evidencia de una implementación ejecutada.

**Presentación propuesta de 10 diapositivas:** problema y objetivo; procesos/alcance; distribución entre motores; ER; modelo documental; seguridad; implementación/datos; demostración CRUD e interfaz; exportaciones/pruebas; conclusiones y aportes de cada integrante.

**Guion de ensayo de 10 minutos, sujeto al tiempo docente:** 1 minuto de contexto; 2 de modelos y decisiones; 4 de demo integrada y CRUD; 1 de permisos; 1 de exportación/restauración y pruebas; 1 de conclusiones. Ambos integrantes intervienen y conocen todo el flujo. Preparar capturas de respaldo y tener los servicios iniciados antes de exponer.

## 14. Paquete de entrega y nombres previstos

Los siguientes archivos son productos por elaborar durante la ejecución; este plan no afirma que ya existan.

- **D1 / R3:** diagramas/ER_telecom.pdf y su fuente editable; diagramas/modelo_documental.pdf y su fuente editable. Cubren los diagramas relacional y no relacional exigidos.
- **D2 / R3-R5:** oracle/01_esquema.sql, 02_seguridad.sql, 03_datos.sql, 04_crud.sql y 05_verificacion.sql; mongodb/01_colecciones.js, 02_indices.js, 03_seguridad.js, 04_datos.js, 05_crud.js y 06_verificacion.js. Incluir instrucciones para el orden de ejecución con sus dependencias administrativas.
- **D3 / R4:** exportaciones/oracle/telecom.dmp y su log; exportaciones/mongodb/telecom.archive.gz; manifiesto de versiones, fecha de corte, conteos y procedimiento de restauración.
- **D4 / R2-R5:** informe/Informe_telecomunicaciones.pdf y fuente editable, incluyendo diccionarios, bibliografía, resultados y anexos.
- **D5 / R8:** presentacion/Exposicion_telecomunicaciones.pptx, con diagramas legibles y guion de demostración.
- **D6 / R6:** app/ con código Python, archivo de dependencias fijadas, .env.example sin secretos y README de instalación/uso.
- **Complementos propuestos:** pruebas/ con casos y resultados; evidencias/ con capturas y archivos referenciados por reportes; seguimiento/bitacora.md; README principal con inventario y pasos de reproducción.

**Empaquetado:** una carpeta o ZIP con portada/inventario y los seis entregables del PDF, siguiendo el formato que habilite el aula virtual. Revisar que todas las rutas internas y archivos de evidencia funcionen en otro equipo.

## 15. Riesgos, prioridades y definición de terminado

- **Oracle o permisos no disponibles:** probar conexiones y exportación tempranamente; coordinar acceso al laboratorio antes de construir la interfaz.
- **Tiempo insuficiente:** conservar diseño, implementación, seguridad, CRUD, exportaciones e interfaz funcional; simplificar apariencia y consultas adicionales. No recortar requisitos evaluados sin decisión docente.
- **Datos huérfanos entre motores:** IDs estables, validación en aplicación/scripts y verificación posterior a cargas y restauraciones.
- **Exportación inútil:** ensayar restauración en F3 y verificar la versión final en F6.
- **Dependencia de un integrante:** revisión cruzada y reproducción desde copia limpia en el equipo del compañero.
- **Cambios de modelo tardíos:** cerrar el diccionario en F1 y registrar cambios posteriores, actualizando scripts, diagramas, pruebas e informe juntos.

### Lista de cierre

- [ ] Tema e, alcance, integrantes y supuestos documentados.
- [ ] Contexto investigado con fuentes, imágenes y mapa conceptual.
- [ ] Justificación completa de qué se guarda en cada motor.
- [ ] ER y diccionario Oracle con todas las claves, relaciones y restricciones.
- [ ] Modelo documental, ejemplos, validadores e índices MongoDB.
- [ ] Scripts de creación/configuración ejecutados en ambas bases.
- [ ] Al menos 30 registros válidos en cada tabla y colección, bajo la interpretación adoptada.
- [ ] Conexiones y CRUD demostrados en ambos motores.
- [ ] Seguridad configurada y pruebas de acceso permitido/denegado registradas.
- [ ] Interfaz funcional con CRUD y consulta integrada.
- [x] Exportaciones finales restauradas y verificadas; ver `RESPALDOS_Y_RESTAURACION.md` y `evidencias/respaldos/ultima_restauracion.json`.
- [ ] Informe, scripts, diagramas, exportaciones, PPTX y aplicativo incluidos.
- [ ] Bitácora de avances actualizada y ambos integrantes preparados.
- [ ] Paquete reproducible y exposición ensayada antes de la semana 15.

El proyecto estará terminado cuando los requisitos R1 a R8 tengan evidencia verificable, los casos críticos pasen y los seis productos exigidos estén listos para entregar. Los archivos académicos ya están preparados; la revisión del equipo, los datos pendientes y las actividades reales de clase y exposición se detallan en `ENTREGA_ACADEMICA.md`.

## 16. Fuentes del plan

**Fuente de requisitos:** DB2_proyecto_enunciado 26-2.pdf, Universidad Ricardo Palma, Base de Datos II 2026-2, páginas 1 a 3; archivo proporcionado por el usuario. La página 4 contiene únicamente el encabezado institucional.

**Referencias técnicas consultadas el 3 de noviembre de 2026:**

- [Python: Tkinter](https://docs.python.org/3/library/tkinter.html).
- [Oracle: conexiones con python-oracledb](https://python-oracledb.readthedocs.io/en/stable/user_guide/connection_handling.html).
- [MongoDB: controlador PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/).
- [MongoDB: validación de esquema](https://www.mongodb.com/docs/manual/core/schema-validation/).
- [MongoDB: tipos de índices](https://www.mongodb.com/docs/manual/core/indexes/index-types/).
- [MongoDB: control de acceso por roles](https://www.mongodb.com/docs/manual/core/authorization/).
- [Oracle: Data Pump](https://docs.oracle.com/en/database/oracle/oracle-database/19/sutil/oracle-data-pump-overview.html).
- [MongoDB: mongodump](https://www.mongodb.com/docs/database-tools/mongodump/).

Estas referencias respaldan las opciones técnicas; no sustituyen la investigación del contexto de telecomunicaciones prevista en F0. Las especificaciones del prototipo son propuestas de diseño y deben adaptarse a las versiones realmente disponibles.
