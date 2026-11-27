# Guion de sustentación de Telecom

Guion propuesto para 12 a 15 minutos. Ajustar al tiempo que indique el docente (**Eduardo Yauri Lozano**). Integrantes confirmados: Jesús Cordova Cornejo, 202212095, y Fabrizio Castillo Jorge, 202311375. El reparto descrito debe acordarse; no acredita aportes individuales ni una práctica oral ya realizada.

## Preparación

Comprobar que la aplicación indique disponibilidad y que ambos motores respondan. Completar el cambio de contraseña personal antes de compartir pantalla. Abrir la presentación, el informe, los modelos y el certificado de exportación. Cerrar cualquier panel con contraseñas o claves. Elegir la copia de ensayo para crear registros; identificarla claramente y no confundirla con la demostración principal.

El ensayo automatizado de la entrega usa bases y cuentas efímeras y se ejecuta con `scripts/entrega/Ensayar.ps1`. La copia se elimina al terminar. Las capturas y los JSON conservan lo comprobado; no se afirma que ambos integrantes ya practicaron ni que ocurrió la exposición.

## Secuencia de exposición

**Minutos 0 a 2 Contexto y diseño.** Presentar el tema e, el problema de relacionar contratación, infraestructura y atención, y el contexto peruano. Aclarar que las cifras OSIPTEL de 2025 contextualizan el sector y que la aplicación usa 900 registros sintéticos. Explicar la selección de Oracle para relaciones y reglas, y MongoDB para registros y documentos anidados.

**Minutos 2 a 4 Modelos.** Mostrar el ER y el modelo documental en PDF A3 o SVG. Explicar cliente, contrato, plan y línea; señalar que un contrato admite cero o una línea. Recorrer una referencia documental a Oracle y un reporte con acciones y evidencias embebidas. Mencionar el catálogo UBIGEO y los objetos auxiliares sin confundirlos con las quince entidades de negocio.

**Minutos 4 a 6 Acceso y consulta.** Usar una cuenta individual. Mostrar el resumen de atención e infraestructura, una ficha de cliente y el expediente de línea. Explicar que la aplicación consulta ambos motores por identificadores. No revelar las credenciales ni cambiar una contraseña personal con la pantalla proyectada.

**Minutos 6 a 9 CRUD y concurrencia.** En la copia de ensayo, crear un cliente temporal con documento sintético único y contacto de dominio example.test. Editar su nombre. Abrir el mismo registro en dos pestañas antes de guardar; guardar en la primera y mostrar que la segunda recibe conflicto, conserva su borrador y permite consultar la versión actual. Crear, editar y eliminar un log técnico temporal para mostrar MongoDB. Revisar la auditoría y eliminar el cliente si no tiene dependencias. El historial debe permanecer.

**Minutos 9 a 11 Permisos e integridad.** Cambiar a una cuenta de consulta y mostrar la ausencia de edición. Explicar el rechazo 403 de la API y las denegaciones del motor registradas en las evidencias. Volver a la cuenta autorizada de la copia y ejecutar una comprobación de referencias. Mostrar el resultado sin hallazgos; no realizar reparaciones innecesarias sobre los datos de muestra.

**Minutos 11 a 13 Reportes y resultados.** Filtrar un reporte por mes, mostrar sus unidades y descargar PDF o CSV. Presentar la matriz de rendimiento: seis escenarios, 99 885 peticiones y cero errores inesperados. Distinguir conflictos 409 previstos y explicar que la carga cerrada local no representa capacidad máxima de producción.

**Minutos 13 a 15 Recuperación y límites.** Mostrar los archivos Data Pump y mongodump, el manifiesto y el certificado. Explicar el corte estable, el remapeo a destinos nuevos, la comparación completa y la conservación del origen. Diferenciar la exportación académica sin verificadores del respaldo privado cifrado. Señalar los cierres H08/H13 y los pendientes actuales: primer ingreso de Fabrizio, otro equipo, copia externa y seguimiento real.

Si el tiempo disponible es doce minutos, reducir la navegación repetida entre módulos y mostrar una captura del conflicto y el certificado de recuperación. No omitir la explicación de los dos motores ni presentar actividades académicas pendientes como realizadas.

## Preguntas de preparación

**Por qué usar ambos motores.** Oracle aplica claves, unicidad, dependencias y reglas sobre acuerdos y recursos. MongoDB conserva registros técnicos con contextos variables y subdocumentos que se consultan juntos. El proyecto no demostró que un producto sea más rápido que el otro.

**Cómo se relacionan sin un JOIN distribuido.** Los documentos almacenan identificadores de entidades Oracle. La API valida referencias y construye el expediente consultando los motores. Un proceso periódico detecta inconsistencias y una reparación explícita queda auditada. No existe una FK ni una transacción global entre ambos motores.

**Por qué se conserva precio_pactado.** El contrato conserva el importe acordado, de modo que cambiar el precio del catálogo no modifica las condiciones históricas de contratos existentes.

**Qué evita que una edición pise otra.** La lectura devuelve una huella de contenido. PUT y DELETE exigen esa versión; el servidor bloquea o compara dentro de la transacción y rechaza la versión obsoleta con 409. La huella no es un contador histórico monotónico; describe el contenido examinado.

**Qué significa auditoría atómica.** El cambio y su evento se confirman o revierten juntos en el motor correspondiente. Los roles de aplicación agregan y consultan historial, pero no lo borran ni reescriben. Un administrador de la base conserva facultades; no se afirma resistencia criptográfica frente a ese administrador.

**Dónde se guardan las sesiones.** En un esquema Oracle auxiliar separado. Se conserva el hash del token y existen reglas de expiración y revocación. Al restaurar una copia se invalidan sesiones e intentos anteriores; las cuentas y sus verificadores se conservan en el respaldo privado.

**Por qué no se entregan las claves.** El docente recibe el modelo, permisos sin claves, muestras y exportaciones académicas. Las contraseñas, verificadores de personas, perfiles DPAPI y claves de recuperación quedan fuera del ZIP. El entorno nuevo requiere credenciales propias.

**Cómo se verificó una restauración.** Se importó en nombres nuevos, se compararon todas las filas y documentos por huella, y se verificaron columnas, restricciones, FK, índices, validadores, CRUD y permisos. La recuperación privada también probó la aplicación desde el código extraído. Los destinos temporales se retiraron y el origen quedó intacto.

**Por qué algunas tablas tienen menos de treinta filas.** Cada una de las quince entidades de negocio tiene sesenta. Los auxiliares responden a su función: cinco cuentas actuales, incluidas dos compartidas desactivadas y una DEMO, un mutex y eventos reales. El corte histórico del día 9 tenía cuatro cuentas. No se inventaron treinta personas ni actividad ficticia para inflar esos objetos. Explicar al docente esta interpretación del mínimo y el propósito de cada tabla.

**Qué prueban los tiempos de respuesta.** Describen seis escenarios HTTP en este equipo, con calentamiento, cinco minutos de admisión y pausa entre acciones. Se informan muestras y percentiles por operación. No prueban saturación, disponibilidad continua ni un despliegue público.

**Qué queda pendiente.** H08 y H13 se cerraron el 10 de noviembre: cambio personal, retiro de cuentas compartidas y prueba con Narrador confirmada por el titular. Los datos de portada (docente **Eduardo Yauri Lozano**, ambos integrantes y fecha **23 de noviembre de 2026**) ya están actualizados en la edición vigente del 23 de noviembre. Quedan pendientes el primer cambio de contraseña de Fabrizio, la instalación y recuperación completas en otro equipo (H15), la copia física externa separada de su clave y las actividades académicas presenciales (seguimiento en clases y exposición de Semana 15).

## Registro real de seguimiento

Completar después de cada clase, con hechos observados:

- Fecha y clase.
- Pregunta del docente.
- Respuesta y evidencia mostrada.
- Persona que intervino y aporte comprobable.
- Observaciones recibidas y siguiente compromiso.

No completar retrospectivamente clases, respuestas o participaciones que no estén acreditadas.
