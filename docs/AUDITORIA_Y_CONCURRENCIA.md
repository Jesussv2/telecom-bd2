# Auditoría y concurrencia web

La web registra las altas, ediciones y eliminaciones de los 15 módulos. En **Historial de cambios** se consulta usuario, fecha en Lima, módulo, identificador, acción y valores anteriores y nuevos. También se abre el historial de un registro desde su ficha, con **Ver historial**. Ambos roles pueden consultarlo; no existen acciones web para modificarlo o borrarlo.

## Persistencia y transacciones

- Oracle: tabla auxiliar `TELECOM_OWNER.AUDITORIA_WEB`. El cambio y su evento se confirman en la misma conexión/transacción. El alta conjunta de contrato y línea genera dos eventos con el mismo identificador de operación; si falla cualquiera, se revierte todo.
- MongoDB: colección auxiliar `telecom_operaciones.auditoria_web`. El documento y el evento se escriben en una transacción de sesión con lectura `snapshot` y confirmación `majority`. La instancia del proyecto en **27018** ahora es el replica set local **bd2rs**, de un nodo, anunciado como `localhost:27018`, con autenticación y keyfile. La instancia de 27017 no se modifica. Un nodo habilita transacciones, pero no aporta redundancia ni alta disponibilidad.
- Si falla la auditoría, tampoco se confirma el cambio de negocio. No se presentan operaciones fallidas como cambios guardados. Este historial no incluye intentos de acceso o modificaciones directas desde consolas.
- Los snapshots guardan el estado leído después de escribir, incluyendo la ubicación auxiliar de estaciones y la precisión real de las fechas BSON. El historial permanece cuando se elimina el registro de negocio.

El operador tiene `SELECT,INSERT` sobre la tabla de auditoría y `find,insert` sobre su colección; el lector solo consulta. Ambos carecen de permisos de actualización o eliminación del historial. Los roles MongoDB ahora se limitan a las seis colecciones de negocio y la colección de auditoría. La comprobación de conexión utiliza una lectura permitida de `consumos_servicio`, sin requerir listar las colecciones.

El propietario/administrador sigue teniendo facultades administrativas. Esta solución protege frente a modificaciones mediante las cuentas de aplicación; no constituye un archivo firmado o resistente a un administrador comprometido. La versión 2 ya permite cuentas por persona y dispone de `jesus.cordova` como cuenta personal inicial. Las cuentas compartidas anteriores se conservan para compatibilidad; sus cambios no se atribuyen retrospectivamente a una persona. Consultar `OPERACION_WEB.md`.

## Conflictos de edición

Cada lectura de detalle devuelve `_version` y cabecera `ETag`. El listado también devuelve la versión del estado mostrado. La versión es una huella SHA256 del contenido completo y normalizado, no un contador ni `version_esquema` de MongoDB.

Las peticiones `PUT` y `DELETE` requieren `If-Match` con esa versión. Sin ella se responde **428**; con una versión obsoleta o un registro eliminado se responde **409**, sin guardar ni generar un evento de éxito. `If-Match: *` no permite saltarse el control.

- Oracle bloquea la fila durante la transacción, vuelve a leer el estado y compara la versión antes de modificarlo. La espera de bloqueo está acotada a cinco segundos; un bloqueo ocupado se comunica con **423** para poder reintentar.
- MongoDB compara la versión dentro de la transacción. Si otro escritor modifica el documento, el driver reintenta la transacción y vuelve a comprobar la precondición. Dos ediciones incompatibles del mismo estado no se confirman ambas.
- Un conflicto conserva los campos escritos y desactiva el guardado. **Consultar versión actual** permite comparar sin sustituir el borrador. Cargar esa versión exige confirmar que se descarta lo escrito. No hay opción de forzar una sobrescritura.

La precondición representa el contenido actual: una secuencia de cambios que restaure exactamente el mismo contenido puede producir la misma huella. Esto es control optimista por estado, no una numeración histórica de revisiones.

## Relación con escritorio y alcance

Los 13 archivos originales protegidos de escritorio permanecen sin cambios. Una modificación realizada desde escritorio invalida una edición web abierta si cambia su contenido. Sin embargo, **escritorio mantiene su comportamiento original**: sus escrituras no crean eventos web ni exigen la versión anterior. Por tanto, las garantías de auditoría y rechazo de ediciones obsoletas corresponden a las escrituras de la web, no a todos los posibles escritores de las bases.

Oracle y MongoDB siguen siendo motores separados: las transacciones descritas protegen el cambio y su auditoría dentro de cada motor; no constituyen una transacción distribuida entre ambos. La versión 2 añade bloqueo coordinado de referencias durante las escrituras web, una revisión periódica y una corrección explícita con versión e historial; su alcance se describe en `OPERACION_WEB.md`.

## Preparación y respaldo

La preparación ya se ejecutó en este equipo. El respaldo previo está en `exportaciones/antes_auditoria_20261104T052500585846Z/`, con los 450 registros de negocio, las tablas geográficas auxiliares y un manifiesto SHA256. Es una instantánea JSON/Extended JSON previa al cambio. Los dumps nativos finales, que incluyen auditoría, ya se generaron y restauraron en destinos aislados; consultar `RESPALDOS_Y_RESTAURACION.md`.

La configuración MongoDB anterior se conserva en `C:/Users/Jesus/BD2-Tools/config/mongod.antes-auditoria.cfg`; el keyfile se mantiene únicamente en el directorio local de configuración. No contiene contraseñas en los scripts del proyecto.

Para preparar un entorno equivalente con el proyecto ya instalado, ejecutar `scripts/Preparar-Auditoria.ps1` antes de arrancar la nueva API. Utiliza las credenciales cifradas existentes, respalda los datos, configura exclusivamente la instancia de 27018 y crea los objetos auxiliares. No modifica las nueve tablas de negocio ni los validadores originales de las seis colecciones.

## Verificación

`scripts/Probar-Web.ps1` incluye `tests_web/test_changes.py`: versiones obligatorias, dos escritores simultáneos en ambos motores, ediciones desde el servicio de escritorio, borrados obsoletos, rollback por fallo de auditoría en altas/ediciones/bajas, persistencia con una nueva instancia API, permisos de historial, contrato/línea, UBIGEO, filtros y precisión temporal BSON.

Con la web iniciada, `scripts/Probar-Auditoria-Web.ps1` verifica en Chrome dos pestañas, conservación y revisión del borrador, historial por registro, valores antes/después, eliminación, filtros, vista móvil y rol de consulta. Evidencias en `evidencias/auditoria/`. Las pruebas eliminan sus registros de negocio temporales; sus eventos permanecen como evidencia de auditoría.

Referencias técnicas: [transacciones en PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/transactions/), [conversión de una instancia MongoDB a replica set](https://www.mongodb.com/docs/v8.3/tutorial/convert-standalone-to-replica-set/) y [autenticación mediante keyfile](https://www.mongodb.com/docs/manual/tutorial/deploy-replica-set-with-keyfile-access-control/).
