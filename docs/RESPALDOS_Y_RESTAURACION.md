# Respaldos finales y restauración comprobada

El paquete contiene respaldos **nativos** de las bases del proyecto y evidencia de restauración. El corte vigente del 23 de noviembre de 2026 incluye los 900 registros de negocio, las ubicaciones auxiliares y el historial de auditoría existente al capturarlo. Es un respaldo lógico del proyecto; no es una imagen de Windows, Docker o del servidor completo.


## Corte académico vigente

La entrega del 23 de noviembre de 2026 usa `scripts/entrega/Preparar-Corte.ps1`, que genera una carpeta nueva `exportaciones/academico_FECHA_ID/`, restaura y verifica el contenido y elimina únicamente sus copias de ensayo al terminar. En esa ruta la web permanece pausada durante captura y restauración y se reactiva después. El certificado registra explícitamente esa limpieza; no se borran ni reemplazan bases originales.

El último corte incluye 540 filas y 360 documentos de negocio, más geografía y auditoría. Se excluyen las siete tablas de identidad. El respaldo operativo completo con identidad y configuración es otro producto, cifrado y privado, descrito en `RECUPERACION_OPERATIVA.md`; no se incluye en el ZIP académico.

Los procedimientos generales descritos debajo conservan sus copias bloqueadas para inspección, salvo que un ejecutor de entrega documente su limpieza. Los respaldos previos mantienen su fecha y su estado histórico.

## Archivos del paquete

- `oracle/telecom.dmp`: exportación de esquema mediante Oracle Data Pump, con las 12 tablas, datos, identidades, restricciones e índices.
- `oracle/exportacion.log`: resultado de Data Pump.
- `oracle/esquema_y_indices.sql`: DDL del esquema para inspección y entrega académica.
- `oracle/permisos_sin_claves.sql`: permisos de aplicación documentados, sin crear usuarios ni establecer contraseñas.
- `mongodb/telecom.archive.gz`: archivo nativo comprimido de mongodump con las seis colecciones de negocio y `auditoria_web`, sus validadores e índices.
- `mongodb/seguridad_sin_claves.js`: roles y asignaciones; solicita claves nuevas solo si faltan usuarios. No se ejecutó sobre las cuentas actuales para producir el respaldo.
- `metadatos/`: conteos, huellas de los datos, estructura Oracle, opciones e índices MongoDB y configuración de permisos sin claves.
- `verificacion/restauracion.json`: resultado de la restauración aislada, pruebas y destinos utilizados.
- `verificacion/oracle_importacion.log` y `mongo_importacion.log`: registros de las importaciones.
- `manifiesto.json`: origen, fecha UTC, SCN de Oracle, versiones y estado de verificación.
- `SHA256.json`: tamaño y SHA256 de los archivos del paquete.

El ZIP está acompañado por un archivo `.sha256.txt` que permite comprobar su integridad. Estas huellas detectan alteraciones accidentales; no son una firma digital independiente.

Las contraseñas, verificadores de contraseñas de usuarios, archivos DPAPI y el keyfile de MongoDB no se incluyen. Los usuarios y permisos se documentan por separado. El export Oracle excluye `USER` y `GRANT`; mongodump no utiliza `--dumpDbUsersAndRoles` ni exporta `admin`.

## Crear otro respaldo y probarlo

En el equipo del proyecto, ejecutar **Respaldar-Y-Probar.cmd**. También puede ejecutarse:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Respaldar-Y-Probar.ps1
```

Requiere el entorno del proyecto preparado, Oracle disponible en 1521 y MongoDB del proyecto en 27018. Las claves se leen del archivo DPAPI existente y se pasan a los drivers en memoria. Los comandos de MongoDB usan un archivo de configuración efímero dentro del perfil local, eliminado al terminar; no se pasan claves en los argumentos del proceso.

Durante la captura se detiene brevemente la web, se bloquean las 12 tablas Oracle contra escrituras y se utiliza `fsync` con bloqueo en la instancia MongoDB de 27018. Se captura el SCN y se genera el Data Pump con `FLASHBACK_SCN`. Esto permite obtener ambos respaldos con los datos detenidos durante esa ventana. Los bloqueos se liberan al finalizar o ante errores normales del procedimiento, y se reabre la web si estaba iniciada. La restauración se prueba después, sin detener la aplicación. Las sesiones actuales se conservan en Oracle y no se invalidan por un reinicio normal de la API.

Los archivos Data Pump se transfieren por la conexión de Oracle, mediante BFILE y UTL_FILE; el procedimiento no depende de `docker cp`. Los archivos se crean con nombres nuevos en el directorio Oracle `BD2_EXPORT_DIR`.

El procedimiento crea un directorio nuevo `exportaciones/entrega_FECHA_ID/`. Nunca reutiliza una carpeta de exportación ni utiliza opciones de sobrescritura de las bases. El acceso directo al paquete más reciente queda en `exportaciones/ultimo_respaldo.txt`.

## Repetir solamente la restauración de prueba

Con un paquete íntegro dentro de `exportaciones/`, ejecutar:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Restauracion.ps1 -Paquete 'C:\ruta\del\proyecto\exportaciones\entrega_FECHA_ID'
```

Se verifica SHA256 **antes** de abrir conexiones de restauración. Cada intento crea destinos nuevos:

- Esquema Oracle `BD2_R_IDENTIFICADOR`, dentro de FREEPDB1, con cuota acotada en `TELECOM_DATA`.
- Base MongoDB `telecom_restore_identificador`, dentro de la instancia del proyecto en 27018.

Son copias **lógicamente aisladas en los mismos servidores**, no servidores físicos independientes. Las tablas originales y `telecom_operaciones` no se sobrescriben. No se utiliza `DROP`, `--drop`, `TABLE_EXISTS_ACTION=REPLACE` ni `TRUNCATE`.

Al finalizar se bloquea la cuenta Oracle de prueba y se revocan sus permisos temporales sobre el directorio de Data Pump. Las cuentas de operador y consulta no reciben acceso a las copias. Estas se conservan para inspección administrativa; no se cambia la configuración de la aplicación para apuntar a ellas. Los intentos que fallen también conservan sus destinos, con la cuenta Oracle bloqueada. El informe identifica la copia que terminó verificada.

La prueba comprueba:

1. Igualdad de datos por tabla y colección mediante SHA256 de las filas/documentos completos normalizados; no se limita a contar registros.
2. Columnas, claves, checks, FK remapeadas al esquema nuevo, índices e identidades Oracle.
3. Validadores, opciones, índices compuestos y sus órdenes en MongoDB.
4. CRUD e identidad automática en Oracle y rechazo de duplicados, importes negativos y referencias inexistentes. Todos los datos de prueba se revierten.
5. CRUD transaccional en MongoDB y rechazo de documentos inválidos; la transacción de prueba se aborta.
6. Conservación del origen y sus permisos, y rechazo del acceso de las cuentas de aplicación a los destinos de prueba.

Los nombres internos generados de índices/constraints, los UUID nuevos de las colecciones y las estadísticas físicas no tienen que ser idénticos. Se compara la estructura lógica. La prueba de identidad puede avanzar la secuencia del destino; no deja filas nuevas ni modifica la secuencia del origen.

## Recuperación real en otro equipo

Para el corte académico aprobado de 900 registros hay una vía de **instalación nueva con respaldo**: `Instalar-Con-Respaldo.cmd`, documentada en [Instalar desde GitHub](INSTALAR_DESDE_GITHUB.md). Crea motores y claves locales, importa directamente en destinos vacíos y verifica la muestra antes del arranque. La prueba `Probar-Restauracion.ps1` descrita antes sigue siendo una comprobación aislada y no activa sus destinos. El ensayo de toda la instalación en otra computadora sigue pendiente de H15.

La restauración automática anterior es una verificación segura. Para recuperar la aplicación en un equipo nuevo se requiere preparar antes versiones compatibles de Oracle y MongoDB, el PDB, tablespace y directorio de Data Pump, usuarios con claves nuevas y las herramientas de importación. Los scripts del proyecto, `INSTALAR_DESDE_GITHUB.md` y `CONEXION_BASES.md` describen la instalación local. Esta entrega no acredita una instalación completa en otro equipo.

Oracle requiere poner `telecom.dmp` en el directorio del servidor asociado a `BD2_EXPORT_DIR`. Con un esquema **nuevo y vacío**, Data Pump permite importar el esquema original o remapearlo. Por ejemplo, el comando siguiente solicita la contraseña y remapea al usuario de destino previamente creado:

```powershell
impdp USUARIO_DESTINO@127.0.0.1:1521/FREEPDB1 DIRECTORY=BD2_EXPORT_DIR DUMPFILE=telecom.dmp LOGFILE=recuperacion.log REMAP_SCHEMA=TELECOM_OWNER:USUARIO_DESTINO
```

MongoDB permite restaurar en una base nueva con namespace remapeado; el comando solicita la contraseña:

```powershell
mongorestore --host=127.0.0.1 --port=27018 --username=bd2_admin --authenticationDatabase=admin --archive='mongodb/telecom.archive.gz' --gzip --nsInclude='telecom_operaciones.*' --nsFrom='telecom_operaciones.*' --nsTo='telecom_recuperada.*' --stopOnError
```

Para que la aplicación actual funcione sin modificar su código, su esquema Oracle esperado es `TELECOM_OWNER` y su base MongoDB es `telecom_operaciones`. En una recuperación real deben reconstruirse esos nombres en un entorno vacío, aplicar los permisos sin claves y registrar las nuevas credenciales en la configuración local. La web requiere un replica set MongoDB para sus transacciones. El respaldo no cambia ni restaura por sí solo la configuración del servidor o las sesiones web.

No ejecutar estos pasos sobre una base operativa existente. La restauración comprobada de esta entrega utilizó exclusivamente destinos nuevos.

## Interrupción y revisión

Un paquete con estado `EXPORTADO_PENDIENTE_RESTAURACION` no debe presentarse como restauración verificada. Cada intento nuevo guarda sus resultados en `verificacion/intento_IDENTIFICADOR/`; si falla, no reemplaza una certificación anterior. Tras un resultado correcto se actualizan el informe principal, las huellas y el ZIP. El directorio definitivo tiene estado `RESTAURACION_VERIFICADA` y un informe principal `VERIFICADO`.

Si se fuerza el cierre del proceso o se apaga el equipo durante la captura, revisar los trabajos Data Pump y el estado `fsyncLock` de **27018** como administrador. Una terminación abrupta puede impedir el bloque `finally`; confirmar primero que no existe otro respaldo activo antes de liberar ese bloqueo. Las conexiones Oracle cerradas liberan sus bloqueos de tabla. `Abrir-Web.cmd` permite reiniciar la aplicación después de resolverlo.

Conservar una copia del ZIP verificado fuera de este equipo. La carpeta y OneDrive no sustituyen por sí mismos una política de recuperación independiente.

Referencias oficiales: [Oracle Data Pump API](https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_DATAPUMP.html), [BFILE y LOB en python-oracledb](https://python-oracledb.readthedocs.io/en/latest/user_guide/lob_data.html), [mongodump](https://www.mongodb.com/docs/database-tools/mongodump/), [mongorestore](https://www.mongodb.com/docs/database-tools/mongorestore/) y [bloqueo fsync para respaldos](https://www.mongodb.com/docs/manual/reference/command/fsync/).
