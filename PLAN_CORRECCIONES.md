# Plan de correcciones de Telecom

Base: revisión integral del 7 de noviembre de 2026, con 21 hallazgos identificados como H01–H21.

Estado actualizado al 10 de noviembre de 2026 (hora de Lima): fases 0–4 verificadas; correcciones técnicas de fases 5–6, recuperación coordinada y entrega sincronizada de fase 7 verificadas. Cerrados H01–H14 y H16–H21, dentro del alcance documentado de cada hallazgo. H08 incluye el cambio personal y retiro autorizado de accesos compartidos; H13 incluye la prueba auditiva con Narrador confirmada por el titular. H15 conserva el ensayo completo en un segundo equipo. Los datos académicos pendientes, el seguimiento real y la exposición corresponden al equipo y al docente.

La preparación conservó el código original, inició historial Git local y verificó un respaldo nativo de los 900 registros de negocio. La validación aislada aprobó 68 pruebas por muestra (30 y 60 registros por entidad), más los recorridos de navegador; no alteró datos, auditorías, identidades, sesiones, permisos ni secuencias de demostración. Guía: [PRUEBAS_AISLADAS.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/PRUEBAS_AISLADAS.md>). Evidencia consolidada: [resumen.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/correcciones_fase01/resumen.json>).

## Objetivo y alcance

Obtener una versión que conserve los datos al editar, aplique reglas comerciales coherentes, identifique a cada operador, pueda recuperarse y coincida con el material entregado al docente. La web será la interfaz principal. La versión de escritorio seguirá disponible para comparación sobre datos separados.

Se mantienen Oracle, MongoDB, la API Python y la interfaz React/TypeScript. La prioridad es corregir los defectos comprobados y hacer repetible la verificación. El acabado visual se revisará después de resolver los recorridos funcionales afectados.

Punto de partida de la revisión: 900 registros de negocio, 60 en cada una de 15 entidades; 58 de 64 pruebas aprobadas; seis fallos asociados a supuestos antiguos de muestra y paginación. Los recuentos se volverán a comprobar al iniciar la ejecución, porque este plan no congela las bases.

## Fase 0. Punto de recuperación e historial

**Hallazgos:** H19 y preparación de H03/H06. **Dependencias:** ninguna.

Trabajo:

- Guardar una copia identificada del código vigente y de la versión original de escritorio, con hashes. Esto debe ocurrir antes de modificar servicios compartidos.
- Revisar las exclusiones e iniciar historial Git local. Excluir credenciales, claves, entornos virtuales, archivos de sesión y exportaciones privadas. No publicar ni enviar el repositorio a ningún servicio como parte de esta tarea.
- Obtener un respaldo previo de los datos actuales con las herramientas existentes y registrar su alcance y sus omisiones. Mientras no se amplíe el exportador, ese respaldo no se presentará como recuperación completa de identidades.
- Preparar una copia privada protegida de la configuración necesaria para recuperar el entorno y planificar la copia independiente del equipo.
- Registrar versiones de motores, paquetes y archivos, además de los conteos de negocio.

**Entregables:** revisión inicial identificable, inventario del entorno, copia original de escritorio y manifiesto del respaldo previo.

**Cierre:** se puede localizar y recuperar el código anterior; los datos tienen un punto de recuperación conocido; no se han incorporado secretos al historial ni al paquete académico. Los cambios de esquema y autenticación esperan a tener su recuperación específica cubierta.

## Fase 1. Pruebas independientes y fiables

**Hallazgo:** H05. **Dependencia:** fase 0.

Trabajo:

- Crear esquemas/bases y cuentas de prueba separados de la demostración, incluyendo identidad y auditoría. Mantener Oracle y MongoDB reales para las pruebas de integración que dependen de sus restricciones y transacciones.
- Impedir que el comando de pruebas de integración use por error los destinos de demostración. La limpieza debe aceptar únicamente destinos de prueba identificados explícitamente.
- Preparar datos controlados y corregir las seis pruebas fallidas por volumen/paginación. No sustituir simplemente 30 por 60 en las aserciones.
- Cubrir conjuntos vacíos, pequeños y que crucen límites de página; verificar filtros, orden, totales y agregaciones contra los datos creados por cada prueba.
- Reunir en un comando la validación de backend, integración, construcción web y recorridos de navegador aplicables.
- Ejecutar una prueba inicial de exportación/restauración del respaldo previo en destinos aislados antes de cambios de esquema o de credenciales.

**Entregables:** entorno de pruebas reproducible, datos controlados y comando de validación documentado.

**Cierre:** las 64 pruebas existentes pasan con expectativas corregidas, además de las nuevas que correspondan; ejecutar pruebas no altera datos, auditoría, identidades ni secuencias de la demostración. Se documentan los destinos usados y el resultado de restauración del corte previo.

## Fase 2. Integridad de datos y coexistencia con escritorio

**Hallazgos:** H01, H02, H06 y H14. **Dependencia:** fase 1.

Fase cerrada: H01 y H02 conservaron documentos y protegieron transiciones. H14 añadió decimales exactos y H06 separó el escritorio sobre una copia de 900 registros con cuentas propias. La comprobación final aprobó 94 pruebas por muestra, con 30 y 60 registros por entidad, y seis recorridos de navegador en cada muestra; también se probaron ambos roles y los widgets del escritorio real. El origen permaneció sin cambios. Detalles: [INTEGRIDAD_DE_DATOS.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/INTEGRIDAD_DE_DATOS.md>), [NUMEROS_EXACTOS.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/NUMEROS_EXACTOS.md>) y [COMPARACION_ESCRITORIO.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/COMPARACION_ESCRITORIO.md>). Evidencia del cierre: [resumen.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/correcciones_decimal_escritorio/resumen.json>).

Trabajo:

- Corregir la edición y la reparación de referencias MongoDB para preservar campos adicionales válidos, incluso anidados. Distinguir entre un campo omitido y una eliminación intencional. Definir por separado la semántica de edición de listas; no fusionar objetos de listas por posición de forma indiscriminada.
- Conservar versión previa, auditoría y transacciones durante la actualización. Un error no debe dejar parcialmente aplicada la operación.
- Definir una matriz de transiciones contrato/línea. Regla propuesta: un contrato activo conserva al menos una línea y una línea activa requiere contrato activo. La creación inicial, cancelación, reasignación, reactivación y eliminación deben respetar un flujo ejecutable y consistente.
- Resolver las transiciones relacionadas dentro de una transacción Oracle y probar dos operadores actuando sobre los mismos registros. Evitar bajas implícitas que el usuario no haya solicitado.
- Dar soporte consistente a Decimal128 en serialización, versiones, auditoría y reportes, con una representación que preserve la precisión. Comprobar también los documentos que ya usan otros tipos admitidos.
- Preparar bases y credenciales de comparación para el escritorio y lanzadores claramente identificados. Conservar su funcionalidad y la instantánea original, evitando escrituras directas del escritorio sobre el origen de la web.
- Añadir pruebas que reproduzcan los defectos encontrados antes de comprobar la corrección.

**Entregables:** operaciones corregidas, matriz de reglas, pruebas de regresión y escritorio conectado al entorno de comparación.

**Cierre:** editar y corregir referencias conserva campos ajenos; las transiciones no producen estados contradictorios; todos los tipos numéricos admitidos pueden leerse y exportarse; el escritorio no puede modificar los datos operativos de la web. Las peticiones con versiones obsoletas siguen siendo rechazadas.

## Fase 3. Identidad, contraseñas y registro de accesos

**Hallazgos:** H07, H08 y H21. **Dependencia:** fases 1 y 2; respaldo privado de identidad comprobado antes de su migración.

Trabajo:

- Ampliar previamente el respaldo privado a las tablas de identidad y verificar su restauración aislada. Esta protección se prepara antes de migrar contraseñas; la automatización y certificación del corte completo se cierran en fase 7.
- Corregir el límite de intentos combinando cuenta y origen, de modo que un acceso correcto de otra persona no reinicie los fallos ajenos. Probar intentos simultáneos y el caso de varios usuarios locales con la misma IP.
- Persistir fallos y bloqueos con información útil para diagnóstico, sin registrar contraseñas ni tokens. Aplicar una política de conservación.
- Almacenar algoritmo y parámetros del hash por usuario. Elegir el coste con mediciones y migrar hashes anteriores de manera compatible; no cambiar constantes de forma que invalide todas las contraseñas existentes.
- Comprobar el primer acceso de jesus.cordova y dejar el cambio de contraseña al titular. Por solicitud del usuario se creó `lucia.demo` (Lucía Torres Vega [DEMO]), explícitamente ficticia y sin administración. La segunda cuenta real corresponde a Fabrizio Castillo Jorge (202311375), incorporado el 10 de noviembre como `fabrizio.castillo`.
- Retirar las cuentas compartidas del uso cotidiano. Verificar primero la cuenta personal administrativa y documentar qué cuentas de demostración se conservarán y con qué permisos, antes de deshabilitar accesos.
- Verificar atribución de cambios, permisos de consulta, caducidad, cierre y revocación de sesiones. Las sesiones persistentes ya existen; se endurece su operación.

**Entregables:** migración compatible de identidad, pruebas de límites y permisos, eventos de seguridad y guía de cuentas.

**Cierre:** el acceso de A no reinicia los fallos de B; los accesos fallidos quedan registrados; las contraseñas anteriores siguen verificándose y migran; los cambios de negocio identifican a una persona. La activación que requiera intervención del titular se registra como pendiente explícito. Las identidades de prueba no se presentan como integrantes reales.

**Resultado técnico:** 91 pruebas web y 21 de escritorio aprobadas en cada muestra (30 y 60 registros por entidad), con siete recorridos de navegador en cada una. Se verificaron la concurrencia sobre Oracle, actualización compatible, persistencia del límite, cambio inicial, revocación y atribución de una escritura a una cuenta individual. La demostración permaneció intacta durante las pruebas aisladas. La migración agregó dos columnas sin alterar los datos anteriores de las tres cuentas existentes; después se creó la cuenta DEMO y se comprobaron los cuatro accesos por HTTP. Los 900 registros comerciales y sus permisos no cambiaron.

**Protección y estado inicial de la fase 3:** respaldo nativo privado cifrado de las siete tablas, con recuperación en otro esquema y comprobación de permisos. Las sesiones previas del destino recuperado se invalidan. En esa fase se mantuvieron activos `operador` y `consulta` hasta el cambio personal y confirmación administrativa del titular. Los eventos se conservan; el archivo/purgado automatizado conforme a la política de 90 días se completó con H16 en fase 5. Guía: [SEGURIDAD_DE_ACCESO.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/SEGURIDAD_DE_ACCESO.md>). Evidencia histórica: `evidencias/correcciones_identidad/`.

**H08, cierre del 10 de noviembre:** Jesús cambió personalmente su clave inicial y volvió a ingresar; la administración y sesión personal fueron comprobadas. Tras autorización expresa se desactivaron `operador` y `consulta` desde la interfaz, conservando sus historiales. Ambas rechazan el ingreso con 401 y tienen cero sesiones. Las verificaciones HTTP no cambiaron datos comerciales ni sus permisos. `lucia.demo` continúa identificada como ficticia. Evidencia: `evidencias/cierre_h08_h13/h08.json` y `accesos_http.json`.

**Incorporación del segundo integrante:** Fabrizio Castillo Jorge, código 202311375, confirmado por el titular el 10 de noviembre. Se creó `fabrizio.castillo` desde la cuenta administrativa de Jesús, con rol operador, sin administración y cambio inicial obligatorio. La contraseña inicial fue introducida y guardada directamente por el usuario, sin comunicarla al agente. El primer ingreso y cambio personal de Fabrizio todavía no están acreditados. Las portadas, presentación y matriz se actualizan con ambos integrantes; docente y sección permanecen pendientes. Evidencia: `evidencias/incorporacion_fabrizio/`.

## Fase 4. Formularios, consultas y accesibilidad

**Hallazgos:** H09, H10, H11, H12, H13 y H20. **Dependencias:** fases 1 y 2; coordinación con fase 3 para sesiones.

Trabajo:

- Corregir el filtrado duplicado de selectores para que las coincidencias del servidor sean seleccionables. Mostrar etiquetas útiles con cliente, documento, contrato o línea, según el campo, y explicar los límites de resultados.
- Mostrar nombres y códigos de negocio en las fichas, incluidos los enlaces directos, con el ID como información secundaria.
- Validar objetos y listas anidadas tanto en navegador como en servidor. Asociar cada error con el campo preciso, colocar el foco de forma adecuada y conservar lo introducido cuando falle el guardado.
- Unificar el manejo de sesión vencida para peticiones de datos y descargas CSV/PDF, con retorno al acceso sin bucles de reintento.
- Hacer coincidir los nombres accesibles con el texto visible; verificar navegación por teclado, foco de modales, mensajes y resultados incompletos del análisis automatizado. Completar las comprobaciones manuales disponibles y declarar su alcance.
- Reescribir la confirmación de eliminación para distinguir el registro borrado, las dependencias que bloquean la operación y la auditoría que permanece.
- Revisar estos recorridos en escritorio y pantalla estrecha, con estados de carga, vacío, fallo, permisos insuficientes y conflicto concurrente.

**Entregables:** componentes corregidos, pruebas de los recorridos y capturas actualizadas.

**Cierre:** la búsqueda por cliente devuelve opciones utilizables; las fichas se entienden sin memorizar IDs; los errores anidados señalan el control exacto; las descargas reaccionan a una sesión caducada; se cierran las discrepancias accesibles confirmadas y los textos describen el resultado real.

**Resultado:** H09, H10, H11, H12 y H20 cerrados. La selección usa las coincidencias del servidor y avisa del límite; contratos, líneas y recursos tienen etiquetas contextualizadas. Las fichas resuelven referencias en listados y enlaces directos, incluido otro enlace dentro del mismo módulo. Las intervenciones/evidencias reciben errores por ruta y foco preciso; un 422 o 409 conserva el borrador. JSON y descargas comparten el manejo de 401; CSV/PDF válidos, fallo, respuesta HTML y cancelación se verificaron. La confirmación identifica el registro y distingue dependencias de auditoría conservada.

**Evidencia:** 103 pruebas web y 21 de escritorio, 18 recorridos de navegador y 10 estados de accesibilidad aprobados en cada muestra de 30 y 60 registros. Las huellas completas del origen permanecieron iguales y los destinos se eliminaron. Las consultas de lectura sobre la aplicación reiniciada también aprobaron sin cambios comerciales ni de permisos. Guía: [FORMULARIOS_Y_CONSULTAS.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/FORMULARIOS_Y_CONSULTAS.md>). Evidencia consolidada: `evidencias/correcciones_formularios_consultas/`.

**H13, cierre del 10 de noviembre:** la revisión anterior de axe no detectó infracciones confirmadas en los diez estados examinados; se conservan los resultados `incomplete` y su revisión de referentes DOM, colores y guardianes de foco de Radix. La prueba pendiente se completó con Narrador de Windows: el titular confirmó lectura de ficha y secciones, etiquetas/ayuda/errores obligatorios, y resultados/selección de línea. El agente contrastó el árbol accesible, `aria-describedby`, `aria-invalid`, cierre con Esc y retorno de foco, selección con Enter y avance con Tab al botón de consulta. Se canceló el formulario vacío sin crear datos. La escucha fue confirmada por el titular; no se grabó audio ni se afirma que el agente lo escuchara. Complementa teclado y geometría en 1440/390 px de la fase anterior; no acredita certificación WCAG ni todos los lectores o dispositivos. Evidencia: `evidencias/cierre_h08_h13/h13.json` y capturas.

## Fase 5. Instalación, operación y mantenimiento

**Hallazgos:** H15, H16 y H18. **Dependencias:** fases 1–4 para refactorizar con protección de pruebas.

Trabajo:

- Parametrizar rutas y preparar una instalación Windows documentada que detecte prerrequisitos y genere configuración propia por equipo, sin depender de secretos de este perfil.
- Diferenciar proceso vivo de aplicación preparada para atender: comprobar dependencias, indicar degradación y registrar errores y último éxito de las comprobaciones periódicas.
- Incorporar supervisión y recuperación del proceso adecuadas al uso local. Probar caídas solo en destinos aislados.
- Definir retención para sesiones, ejecuciones de consistencia y eventos, preservando la trazabilidad requerida.
- Aplicar formato y controles automáticos. Separar gradualmente rutas, casos de uso y acceso a datos; extraer comportamientos compartidos de interfaz y eliminar CSS obsoleto con comprobación visual.
- Ensayar instalación y recuperación en un entorno limpio. Si no hay una segunda máquina disponible, dejar claramente pendiente esa comprobación; una simulación local no la sustituye.

**Entregables:** guía y preparación de instalación, estado de dependencias, registros de operación, política de conservación y estructura mantenible.

**Cierre:** la aplicación informa de una dependencia caída; los fallos periódicos no desaparecen en silencio; el arranque y la recuperación se pueden repetir siguiendo la guía; los cambios tienen diferencias legibles y un comando uniforme de comprobación.

**Resultado del bloque, 8 de noviembre:** H16 y H18 verificados. Las muestras de 30 y 60 registros por entidad aprobaron cada una 116 pruebas web y 21 de escritorio, 21 grupos de navegador, reinicio del servidor con sesión persistente, fallos/recuperación de conexiones Oracle y MongoDB y retención cifrada con rechazo de clave alterada. Los motores originales permanecieron encendidos; los destinos temporales se eliminaron y la demostración no cambió. Un pase adicional de 14 pruebas dirigidas comprueba el guardado/restablecimiento del estado y las protecciones de retención vigentes. La revisión visual final del aviso incluye geometría de texto, escritorio/móvil y dos análisis axe sin infracciones detectadas. Los controles de formato, tipos y compilación están integrados en el lanzador.

**H15, cierre parcial:** rutas y fuentes portables, detección de herramientas, dependencias fijadas e instalador por etapas documentados. Dos perfiles nuevos generaron claves propias cifradas sin cambiar el perfil actual ni iniciar motores. No se ejecutó una instalación completa en otro equipo y no se afirma restauración completa: continúan pendientes el ensayo de instalación y la recuperación coordinada de fase 7. Guías: `INSTALACION_WINDOWS.md` y `OPERACION_Y_MANTENIMIENTO.md`. Evidencia consolidada: `evidencias/correcciones_operacion/resumen.json`.

## Fase 6. Rendimiento con carga representativa

**Hallazgo:** H17. **Dependencias:** entorno aislado y recorridos corregidos de fases 1–5.

Trabajo:

- Medir mediante HTTP real sobre datos aislados: acceso, búsquedas, listados, expedientes, escrituras, conflictos concurrentes y exportación de reportes.
- Usar volúmenes identificados, incluidos 60 registros por entidad y un conjunto mayor reproducible; no ampliar la muestra de demostración para ejecutar carga.
- Comparar 1, 5 y 10 usuarios, calentamiento y carga sostenida de al menos cinco minutos en los escenarios elegidos. Registrar límites del equipo y coste de preparación.
- Definir objetivos por operación antes de evaluar el resultado; guardar duración, p50/p95/p99, errores inesperados, conflictos esperados y consumo de recursos.
- Inspeccionar consultas, índices y bloqueos, incluido el acceso serializado a identidades. Optimizar únicamente los cuellos de botella demostrados y repetir el escenario afectado.

**Entregables:** escenarios, datos y resultados reproducibles, con objetivos y conclusiones limitadas a la carga probada.

**Cierre:** no hay pérdidas ni sobrescrituras silenciosas bajo concurrencia; se cumplen los objetivos acordados o se documenta y corrige el cuello de botella. Los rechazos esperados por versión no se cuentan como errores del servidor. No se equiparan mediciones HTTP con TestClient.

**Resultado del bloque, 8 de noviembre:** H17 verificado. Se completaron seis escenarios TCP/HTTP con 60 y 3000 registros por entidad, 1/5/10 usuarios, veinte segundos de calentamiento y al menos 300 segundos de admisión por escenario. Las 99 885 peticiones medidas tuvieron cero errores inesperados y 8248 conflictos de versión previstos. Las dieciocho operaciones cumplieron sus objetivos p95 en cada escenario. Las escrituras aceptadas coincidieron exactamente con su auditoría y actor; los conflictos conservaron al ganador y el CRUD dejó intactas las quince entidades del destino. Los destinos se retiraron y coincidió la huella completa del origen, que conserva sus 900 registros de negocio.

Las calibraciones identificaron coste de PDF y espera del bloqueo Python de identidades. Se optimizó la composición, se aislaron PDF en dos procesos y se habilitaron lecturas Oracle concurrentes sin retirar `AUTH_MUTEX` de las escrituras. El PDF de comprobación mantuvo 2800 filas y 176 páginas, orden, caracteres y texto literal. En el escenario ampliado de diez usuarios, el p95 PDF fue 2016,76 ms frente al objetivo de 5000 ms. Se conservaron calibraciones y perfiles; no se presentan como carga sostenida.

La regresión aislada y el navegador pasaron en ambas muestras; siete comprobaciones dirigidas adicionales verificaron generación, medición, protección de credenciales y contenido PDF. La página Rendimiento muestra resultados reales, filtros, estados y alcance; cinco comprobaciones de interfaz y dos análisis axe no detectaron infracciones en los estados examinados. No acredita ayudas técnicas ni dispositivos físicos. Guías: `RENDIMIENTO_PROTOCOLO.md`, `RENDIMIENTO_OPERACION.md` y `RENDIMIENTO_RESULTADOS.md`. Datos: `evidencias/correcciones_rendimiento/resultado.json`; cierre: `verificacion/resumen.json` dentro de esa carpeta. Los resultados describen un flujo cerrado local, no saturación máxima ni capacidad de producción.

## Fase 7. Recuperación completa y entrega académica

**Hallazgos:** cierre de H03 y H04. **Dependencias:** correcciones estabilizadas y verificación de fases anteriores.

Trabajo:

- [x] Completar el exportador de respaldo operativo privado con datos, identidades, permisos y configuración recuperable. Protegerlo y distinguirlo del material académico sin secretos ni verificadores de contraseña.
- [x] Obtener un corte coordinado entre ambos motores, con escrituras controladas, y registrar el alcance temporal. No afirmar consistencia global por combinar dos exportaciones independientes.
- [x] Restaurar en destinos aislados; verificar contenido, restricciones, índices, permisos y acceso. Documentar la invalidación de sesiones previas y la recuperación de cuentas.
- [x] Generar una nueva carpeta de entrega desde la versión identificada, con manifiesto y hashes. Mantener el respaldo previo y los certificados históricos identificados como tales.
- [x] Actualizar generadores, informe, modelos, evidencia CRUD/seguridad, scripts, manuales y presentación. Comprobar que las afirmaciones y capturas corresponden a la versión entregada.
- [x] Completar portada únicamente con los datos reales disponibles y dejar los restantes identificados como pendientes hasta que se proporcionen.
- [x] Comprobar mediante ensayo técnico automatizado el acceso individual sintético, consulta, CRUD, rechazo por permisos, conflicto concurrente, auditoría, consistencia, reportes y evidencia de recuperación.
- [ ] Practicar oralmente con los integrantes reales y realizar la exposición. El ensayo automatizado no sustituye estas actividades.

**Avance de recuperación (puntos 1 y 2):** respaldo privado AES-256-GCM con dos esquemas Oracle y MongoDB en el mismo intervalo estable; 900 registros de negocio, catálogos, auditorías, cuatro identidades, permisos, configuración y código. Clave transferible fuera de OneDrive, separada del paquete, además de DPAPI. Recuperación con remapeo y credenciales técnicas nuevas; 27 peticiones API, 14 denegaciones en motores, CRUD y auditoría, conflictos y sesiones persistentes comprobados desde el código recuperado. Rechazo de una cookie sintética previa y purga de sesiones, intentos y leases solo en el destino. Origen intacto; destinos y temporales retirados; web principal reactivada. Ensayo de fallo de exportación y 15 pruebas del protocolo aprobados. Guía: `RECUPERACION_OPERATIVA.md`; evidencia consolidada: `evidencias/correcciones_recuperacion/resultado.json`. No se ha acreditado copia externa ni ensayo en otro equipo (H15).

**Cierre técnico de entrega (puntos 3, 4 y 5):** informe DOCX/PDF de 39 páginas, modelos PDF A3 de siete páginas y fuentes editables, presentación de 16 diapositivas con notas y guion de 12 a 15 minutos. Exportación académica de 540 filas y 360 documentos, restaurada y comparada con sus restricciones, índices y validadores; destinos retirados. Ensayo actual de siete grupos generales y ocho de demostración, con trece capturas nuevas; origen completo intacto. Revisión visual de todas las páginas y diapositivas, validación estructural e importación de la presentación y cuatro pruebas del control de privacidad. La edición previa de comprobación validó 529 archivos, 298 fuentes, los trece originales del escritorio y diecisiete requisitos con rutas existentes, sin coincidencias de material privado activo. Evidencias: `evidencias/entrega_final/documentos.json`, `comprobacion_preflight.json`, `paquete.json` y el ensayo `ensayo_20261109T160250Z_0954d3`. El ZIP final conserva su manifiesto y SHA256; los respaldos privados no se distribuyen. En la edición del día 9 quedaron pendientes segundo integrante/código, docente, sección, seguimiento y sustentación. El integrante y su código se confirmaron el día 10; siguen pendientes docente, sección y actividades reales. No se acredita ejecución nativa de Office ni instalación en otra máquina.

**Entregables:** respaldo operativo probado, exportaciones académicas, informe, diagramas, presentación, aplicación y paquete final coherente.

**Cierre:** la restauración reproduce el corte vigente y sus permisos; código, datos y documentos coinciden; cada requisito del PDF tiene evidencia identificable; no se distribuyen secretos. El seguimiento en clase y la evaluación del docente no pueden acreditarse mediante pruebas de software.

## Seguimiento de los 21 hallazgos

La casilla se marcará únicamente con evidencia de aceptación. Preparar un cambio o compilar no basta para cerrar un hallazgo.

- [x] H01 — Preservación de campos MongoDB — fase 2; incluye edición, reparación y grupos opcionales con metadatos adicionales.
- [x] H02 — Reglas contrato/línea — fase 2; altas, cambios de estado, reasignación, borrado y concurrencia verificados.
- [x] H03 — Respaldo y restauración completos — fase 7; corte coordinado con identidades/configuración/permisos, recuperación y aplicación aisladas verificadas en el equipo actual.
- [x] H04 — Entrega sincronizada — fase 7; documentos, modelos, exportaciones nativas, fuentes, interfaz compilada, evidencias y matriz del PDF comprobados mediante manifiesto y hashes. Los actos académicos y datos personales pendientes se declaran expresamente.
- [x] H05 — Pruebas aisladas y corregidas — fase 1; 53 web y 15 escritorio aprobadas en cada una de las dos muestras, más navegador.
- [x] H06 — Escritura segura de la versión de escritorio — fase 2; copia persistente y cuentas independientes, sin acceso al negocio ni identidades de la web.
- [x] H07 — Límite de intentos y registro de fallos — fase 3; comprobado entre cuentas, orígenes, reinicios y procesos concurrentes.
- [x] H08 — Uso de cuentas individuales — cambio personal e ingreso administrativo confirmados; `operador` y `consulta` desactivadas por autorización expresa, sin sesiones y con rechazo HTTP 401. La cuenta DEMO no representa al segundo integrante real.
- [x] H09 — Resultados válidos en selectores — fase 4; contexto comercial, límite y teclado comprobados.
- [x] H10 — Referencias comprensibles en fichas — fase 4; listado, enlace directo, reintento y recursos por elemento comprobados.
- [x] H11 — Validación y errores anidados — fase 4; navegador/API, foco, asociaciones, preservación de metadatos y borrador comprobados.
- [x] H12 — Sesión vencida en descargas — fase 4; manejo compartido JSON/CSV/PDF sin reintentos ni falsas descargas.
- [x] H13 — Nombre accesible y texto visible — correcciones y comprobaciones anteriores complementadas por tres recorridos con Narrador confirmados auditivamente por el titular; alcance y límites documentados.
- [x] H14 — Soporte de Decimal128 — fase 2; precisión en lectura, versión, edición, JSON técnico, auditoría, totales y exportaciones verificada.
- [ ] H15 — Instalación repetible — preparación de dos perfiles verificada en fase 5; pendiente instalación completa en segundo equipo.
- [x] H16 — Disponibilidad, recuperación y retención — fase 5; fallos de conexiones, reinicio con sesión persistente y archivo cifrado antes de purgar, verificados sin intervenir en los motores originales.
- [x] H17 — Rendimiento representativo — fase 6; seis escenarios de cinco minutos, 99 885 peticiones, objetivos por operación cumplidos, auditoría exacta y origen conservado.
- [x] H18 — Estructura y controles de mantenimiento — fase 5; API separada, formato, controles de tipos/reglas y pruebas principales sin dependencia del perfil de herramientas de Codex.
- [x] H19 — Historial versionado — fase 0; corte inicial 040dd30 y copia de código previa verificada.
- [x] H20 — Mensaje correcto de eliminación — fase 4; borrado con auditoría conservada y bloqueo por dependencias comprobados.
- [x] H21 — Hash de contraseñas compatible y actualizado — fase 3; metadatos por cuenta, migración sin alterar verificadores y actualización tras autenticar, verificados y aplicados.

## Forma de ejecutar y comunicar el trabajo

Cada bloque tendrá un cambio acotado, pruebas pertinentes y evidencia en una carpeta nueva. Se registrará qué se corrigió, cómo se verificó y qué sigue pendiente. Las correcciones de datos y las migraciones se probarán primero fuera de la demostración; una restauración de prueba nunca sustituirá el origen.

Las fases 0–4 quedaron verificadas dentro de su alcance. En las fases 5–6 solo permanece el pendiente técnico H15: instalación completa y recuperación en un segundo equipo. La fase 7 tiene recuperación y productos técnicos de entrega verificados; el cierre H08/H13 del 10 de noviembre complementa la edición histórica del día 9. Siguen pendientes las actividades académicas reales del equipo y el traslado físico del respaldo. No se estiman fechas sin conocer la fecha de entrega ni el entorno adicional disponible.
