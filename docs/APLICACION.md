# Aplicación de operaciones de telecomunicaciones

Interfaz de escritorio en Python/Tkinter conectada a una copia local independiente de Oracle y MongoDB para comparación. La web conserva los datos operativos. La versión original de escritorio está archivada y verificada; la versión activa incorpora las correcciones de integridad compartidas.

## Abrir y utilizar

- Ejecutar `Abrir-Aplicacion.cmd` desde la carpeta del proyecto. Inicia las bases y abre una sesión de operador.
- Ejecutar `Abrir-Consulta.cmd` para una sesión de lectura. Los controles de escritura están deshabilitados y ambas bases deniegan modificaciones a esas cuentas.
- La aplicación usa las credenciales cifradas del usuario de Windows. No se escriben contraseñas en el código fuente.
- Cerrar la aplicación no apaga los motores. Para terminar la sesión de trabajo, usar `Detener-Entorno.cmd` después de cerrar las ventanas de la aplicación.

Las bases y las cuentas de comparación de esta máquina están preparadas. Para comprobar o preparar el perfil, ejecutar `Preparar-Comparacion.cmd`; reutiliza una copia existente y no descarta sus cambios. `Preparar-Comparacion.cmd -NuevaCopia` crea otro destino y conserva el anterior. Requiere un respaldo nativo certificado cuyos datos coincidan con el origen; si han cambiado, ejecutar primero `Respaldar-Y-Probar.cmd`. Los cambios del escritorio no se sincronizan con la web. Consulta `COMPARACION_ESCRITORIO.md`.

## Áreas y operaciones

**Resumen:** presenta clientes, líneas, solicitudes pendientes (abiertas o en proceso) y eventos críticos registrados. Incluye las cinco solicitudes más recientes y accesos directos a clientes, pagos, alertas críticas y expedientes. Los eventos críticos representan registros de severidad crítica, no una afirmación de que todos sigan activos.

**Clientes y servicios:** clientes, planes, contratos y líneas. El alta de contrato abre dos pestañas: condiciones comerciales y línea asociada. Ambos registros se guardan dentro de una transacción Oracle; si la línea es inválida o está duplicada, se revierte también el contrato. Los clientes y planes deben estar activos al contratar.

**Pagos y atención:** registro/edición de pagos y solicitudes. Para anular un pago, cambiar su estado a ANULADO. Para cerrar una solicitud, seleccionar CERRADA y completar una fecha de cierre posterior o igual a la apertura. Para una solicitud abierta o en proceso, dejar vacía la fecha de cierre.

**Infraestructura:** estaciones base, antenas y equipos. Las listas de selección permiten vincular los recursos con sus estaciones. Se impide trasladar un recurso a otra estación si sus eventos históricos quedarían incoherentes.

**Monitoreo:** consumo de servicios, calidad de señal, conexiones, eventos de red, logs técnicos e informes de incidencias. Cada colección dispone de alta, búsqueda, edición y eliminación. Estas operaciones de modificación se usan con los datos sintéticos del laboratorio. Se comprueban las referencias Oracle antes de escribir documentos.

**Expediente de línea:** seleccionar una línea por su identificador y número y pulsar Ver expediente. Presenta una cabecera con cliente, plan, precio y estado, y pestañas de consumo, conexiones y solicitudes/informes. Agrega consumo por servicio/unidad, últimas 20 conexiones y últimos 20 informes desde MongoDB; también muestra las solicitudes asociadas. El consumo corresponde a todo el historial, sin filtro mensual en esta versión.

## Formularios, búsqueda y eliminación

1. Seleccionar el área y el módulo en las pestañas superiores. Las pestañas se distribuyen en varias filas cuando no caben a lo ancho.
2. Utilizar Buscar para filtrar por texto o identificador y combinarlo con el filtro de estado, severidad, resultado o nivel del módulo. Las coincidencias son literales. Limpiar quita ambos filtros. Los resultados se consultan en el servidor por páginas de 25, sin el antiguo límite de 300; Anterior y Siguiente permiten recorrerlos. Pulsar una cabecera ordena los resultados y alterna el sentido de orden.
3. La tabla muestra las columnas principales. Doble clic o Ver ficha abre todos los campos en modo lectura. Para modificar, seleccionar la fila y pulsar Editar. Las acciones que necesitan una selección permanecen deshabilitadas hasta elegir una fila.
4. Los formularios agrupan campos por tarea. Las estrellas señalan campos obligatorios; los errores de formato aparecen debajo del campo y se enfoca el primero que requiere atención. Guardar conserva los valores ante un fallo y muestra el registro guardado en el listado. Cancelar o Escape solicita confirmación si hay cambios pendientes.
5. Para eliminar, seleccionar una fila y confirmar. Los padres con dependencias Oracle y los registros maestros asociados a documentos MongoDB no se eliminan. Utilizar sus estados para una baja de negocio.

Los campos vacíos opcionales se guardan como NULL en Oracle o se omiten en MongoDB. Las fechas se escriben como AAAA-MM-DD; las marcas de tiempo, como AAAA-MM-DD HH:MM:SS en hora de Lima. La aplicación convierte estas últimas a UTC para almacenarlas y las vuelve a presentar en Lima.

Las acciones y evidencias de los informes se administran con tablas y botones Agregar, Editar selección y Quitar selección. Cada elemento abre un formulario de campos concretos; no requiere escribir JSON. Los identificadores de recursos relacionados se escriben separados por comas. Los objetos libres de detalle/contexto conservan un editor JSON, porque admiten atributos variables; las métricas simples y referencias tienen campos individuales.

Si se incluye una evidencia, agregar también el archivo a la ruta indicada para el paquete final. Esta versión valida que las rutas sean relativas, sin componentes de acceso al directorio superior; no copia automáticamente archivos adjuntos. Se puede dejar la tabla de evidencias vacía cuando no hay archivos.

Atajos: Ctrl+F enfoca la búsqueda, Ctrl+N abre un alta, F5 actualiza, F2 edita la fila elegida, Ctrl+S guarda el formulario y Escape lo cierra con comprobación de cambios pendientes. Las operaciones en curso bloquean temporalmente las acciones para evitar envíos repetidos.

## Cuentas y estructura

- Diseño: TELECOM_OWNER mantiene la propiedad de las tablas.
- Aplicación: TELECOM_APP, con CREATE SESSION y SELECT/INSERT/UPDATE/DELETE sobre las nueve tablas. La interfaz no usa SYS ni TELECOM_OWNER.
- Lectura: TELECOM_LECTOR, con CREATE SESSION y SELECT sobre las tablas.
- MongoDB: telecom_app mantiene el rol CRUD ya preparado; telecom_lector tiene lectura.
- Los accesos de operador/consulta corresponden a una demostración local. La autorización de las operaciones se aplica en los motores de base de datos.

Código organizado en `app/metadata.py` (campos), `app/service.py` (conexiones y negocio), `app/desktop.py` (navegación y ventanas), `app/forms.py` (formularios), `app/presentation.py` (etiquetas y columnas), `app/formatting.py` (formatos), `app/ui.py` (entrada compatible) y `app/__main__.py` (arranque). Los datos de consulta usan parámetros; filtros y columnas de orden provienen de listas permitidas. Las operaciones de red se ejecutan fuera del hilo de la ventana.

Las consultas cruzadas no constituyen una transacción distribuida. La creación contrato/línea es atómica dentro de Oracle; las escrituras MongoDB validan primero sus referencias. Debe conservarse la verificación periódica de referencias si se modifican las bases directamente desde consolas o se permiten varios escritores simultáneos.

## Validación ejecutada

Ejecutar `scripts/Probar-Aplicacion.ps1` para repetir las pruebas funcionales contra las bases locales. Sus registros temporales se eliminan en orden de dependencia y se conservan las muestras iniciales.

Cuatro pruebas de integración contra las bases aprobadas:

- Crear, leer, editar y eliminar en las 9 tablas y 6 colecciones; referencias válidas, rechazo de referencias inexistentes, protección de historial y consulta del expediente integrado.
- Alta atómica de contrato/línea y reversión del contrato ante línea duplicada.
- Lectura con cuentas de consulta, rechazo de escritura directamente en ambos motores y búsqueda que trata un texto con apariencia de SQL como datos.
- Paginación sin solapamientos, filtros de estado/severidad combinados con orden y rechazo de nombres de columnas no permitidos.

Cinco pruebas de widgets con un servicio simulado aprobadas: paginación/selección/orden, bloqueo de acciones en consulta, mensajes de campos y detección de cambios, conservación de acciones estructuradas y visibilidad de botones/paginación en ventanas de 1000 × 680. No escriben datos de negocio. En total, nueve pruebas automatizadas para esta versión.

Se revisaron visualmente el nuevo resumen y los listados. Se corrigió una pérdida de espacio para los botones inferiores al reducir el tamaño de la ventana y se añadió la prueba de geometría correspondiente. Después de las pruebas de negocio se verificó que las 9 tablas y 6 colecciones conservaran 30 registros cada una: 450 registros y cero referencias huérfanas.

Quedan para las próximas etapas la investigación e informe académico, la presentación, la exportación final de las bases de negocio y la ampliación del guion de exposición. La aplicación inicial ya permite demostrar CRUD y consulta integrada.

Referencias técnicas: [widgets ttk de Python](https://docs.python.org/3/library/tkinter.ttk.html), [variables enlazadas de python-oracledb](https://python-oracledb.readthedocs.io/en/stable/user_guide/bind.html).
