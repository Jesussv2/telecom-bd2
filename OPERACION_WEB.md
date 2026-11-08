# Operación web: usuarios, sesiones, consistencia y rendimiento

Actualización del 8 de noviembre: disponibilidad real, supervisor local, retención y controles de mantenimiento se detallan en [OPERACION_Y_MANTENIMIENTO.md](OPERACION_Y_MANTENIMIENTO.md). La preparación de otro equipo se documenta en [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md).

La aplicación principal continúa en `http://127.0.0.1:8770/`. Las correcciones actuales de acceso se detallan en [SEGURIDAD_DE_ACCESO.md](SEGURIDAD_DE_ACCESO.md). La versión de escritorio utiliza una copia persistente independiente y cuentas técnicas propias. Se conserva un archivo verificado del código anterior a la web para comparación histórica.

## Acceso individual

La cuenta personal inicial es **jesus.cordova**, de Jesús Cordova Cornejo, con permisos de operador y administración de accesos. La contraseña inicial se consulta localmente con `Ver-Accesos-Web.cmd`; no está en el repositorio ni en las evidencias. El primer ingreso obliga a elegir una contraseña nueva. Después, la contraseña inicial deja de funcionar y no permite recuperar la nueva.

En **Usuarios y accesos**, un administrador puede crear cuentas por persona, asignar consulta u operación, delegar administración, desactivar cuentas y restablecer contraseñas. Un restablecimiento obliga a cambiar la clave en el siguiente ingreso. Las cuentas no se eliminan y su usuario no cambia, para conservar la atribución histórica. Cambiar permisos, desactivar o cambiar/restablecer la clave revoca las sesiones de esa persona. Se impide desactivar o quitar privilegios al último administrador activo.

Las cuentas `operador` y `consulta` se conservan para compatibilidad con las demostraciones anteriores. Para atribuir cambios a una persona se debe utilizar su cuenta individual. Después de verificar el acceso personal, el equipo puede desactivar la cuenta compartida de operación desde la administración; las escrituras anteriores siguen identificadas como `operador`, sin asignarlas retrospectivamente a Jesús. Cada integrante adicional debe disponer de su propia cuenta.

Se incorporó `lucia.demo` (Lucía Torres Vega **[DEMO]**), una operadora ficticia sin administración y con cambio inicial obligatorio. No sustituye la cuenta del segundo integrante real ni sus datos académicos. El primer cambio de contraseña personal de Jesús continúa siendo una acción del titular.

Las credenciales de Oracle y MongoDB siguen siendo cuentas técnicas por función. La identidad personal se valida en la API y se registra como actor de los cambios; no se crea una cuenta nativa de cada motor por cada persona.

## Persistencia y separación de permisos

Oracle conserva siete tablas auxiliares en `TELECOM_AUTH_OWNER`: usuarios, sesiones, intentos, eventos de seguridad, informes de consistencia, exclusión de trabajos y una fila de coordinación transaccional. El propietario está bloqueado. La API utiliza `TELECOM_AUTH`, con permisos específicos sobre esos objetos y sin acceso a las tablas comerciales. Las cuentas comerciales conservan sus permisos anteriores.

Las contraseñas se guardan como scrypt con una sal aleatoria por cuenta. La base conserva SHA256 del token de sesión, no el token que entrega al navegador. La cookie sigue siendo HttpOnly y SameSite Strict, con protección CSRF y validación de origen en escrituras. El entorno continúa siendo HTTP local en loopback.

El algoritmo y sus parámetros se registran por cuenta. El perfil anterior sigue verificándose y se actualiza después de un acceso correcto; las altas y cambios usan N=16384, r=8, p=5 y dklen=64. Los intentos se limitan por cuenta/origen sin borrar fallos ajenos al entrar correctamente; se persisten fallos y bloqueos sin secretos. Las reglas, pruebas y límites de recuperación están en la guía de seguridad.

Una sesión dura como máximo ocho horas y caduca después de 30 minutos de inactividad. Su última actividad se actualiza como máximo una vez por minuto, por lo que el vencimiento por inactividad tiene esa precisión. Las fechas de expiración y los intentos de acceso son persistentes. Reiniciar el servidor no renueva los plazos, no restablece las contraseñas y no reactiva usuarios desactivados.

Se comprobó un reinicio real conservando la cookie y el CSRF de una sesión activa: `evidencias/operacion/reinicio.json`. Una base de identidades no disponible impide autenticar; la API no pasa a un modo de acceso sin contraseña. Los tests aislados usan SQLite temporal como adaptador de pruebas; la aplicación instalada persiste en Oracle.

Para preparar estos objetos en otro entorno compatible ya instalado, ejecutar `scripts/Preparar-Operacion.ps1` y después `Abrir-Web.cmd`. El script agrega secretos cifrados con DPAPI al archivo de configuración local y crea los objetos de forma idempotente. `oracle/10_identidades.sql` documenta su estructura sin claves ni datos. La inicialización solo inserta cuentas ausentes: no sobrescribe contraseñas o permisos al reiniciar.

Si la estructura ya existía antes de incorporar los parámetros por usuario, ejecutar `scripts/Migrar-Identidades.ps1`: primero genera y restaura un respaldo privado y luego agrega las columnas conservando los verificadores anteriores.

## Revisión y corrección de referencias

**Consistencia de datos** muestra informes persistentes de las seis colecciones de negocio. Se revisan las referencias principales a líneas, antenas, equipos, estaciones y solicitudes; también los identificadores dentro de `recursos.id_antena` y `recursos.id_equipo`. Los eventos de red deben asociar antenas/equipos de la estación indicada.

El servidor ejecuta una revisión después del arranque y luego cada 15 minutos mientras está activo. Un administrador puede usar **Revisar ahora**. Una exclusión persistente impide superponer revisiones entre procesos. Cada ejecución se acota a dos minutos; un fallo se guarda como revisión incompleta y no como éxito. Los informes conservan el conteo total y los primeros 50 hallazgos; se muestran las 20 ejecuciones más recientes. No se borran documentos automáticamente.

Oracle se lee mediante una transacción de solo lectura y MongoDB se recorre posteriormente. Son lecturas sucesivas de motores diferentes, no una instantánea distribuida. Los cambios simultáneos pueden requerir una segunda comprobación antes de intervenir.

Procedimiento para un hallazgo:

1. Confirmar el documento y consultar en el módulo correspondiente qué registro debe ser su destino. Repetir la revisión si hubo cambios simultáneos.
2. Con una cuenta administradora y operadora, elegir **Corregir referencias**, introducir los identificadores correctos y explicar el motivo. Si hay varias referencias inválidas en el documento, corregirlas juntas.
3. La API verifica los destinos y exige la versión que se revisó. Un documento modificado recibe un conflicto y debe volver a consultarse. No se puede reemplazar cualquier campo mediante este endpoint.
4. El cambio y sus valores anteriores/nuevos se auditan en la misma transacción MongoDB. La operación y el motivo quedan registrados en los eventos de seguridad Oracle. Son registros de motores separados; si la confirmación del segundo registro falla, comprobar primero el historial de negocio antes de reintentar.
5. Ejecutar otra revisión y comprobar que desapareció el hallazgo. Si el destino correcto se desconoce, conservar el documento para investigación; no inventar un registro ni borrar evidencia para ocultar el problema.

Los escritores web ahora bloquean las referencias Oracle en un orden estable y mantienen esos bloqueos hasta confirmar la escritura MongoDB. Así se coordina una alta o reasignación documental con una baja concurrente de su destino. Se probó que la baja espera y rechaza eliminar un recurso cuando la referencia documental ya se confirmó. Esta coordinación no impone una FK nativa entre motores ni cubre consolas o el escritorio original; la revisión periódica sigue siendo necesaria.

## Medición de rendimiento

La pantalla **Rendimiento** presenta la última medición. Se registraron 640 peticiones de lectura paginada/búsqueda, con concurrencias de 1, 5 y 10 usuarios: 320 en el servidor por HTTP real y 320 en una API aislada con 10 000 clientes Oracle y 10 000 consumos MongoDB. La variante ampliada utiliza diez identidades sintéticas, autenticación persistente Oracle, las restricciones PK/UNIQUE Oracle e índices MongoDB del modelo. Los demás módulos mantienen 30 registros de muestra.

No hubo respuestas erróneas. Con diez usuarios simultáneos, el percentil 95 fue 91,96 ms en el servidor actual y 142,39 ms en la variante ampliada. Los resultados completos incluyen mediana, percentil 95, máximo, errores y peticiones por segundo en `evidencias/rendimiento/resultado.json`.

Son escenarios con transportes distintos: la API ampliada usa TestClient ASGI en proceso y no incluye el coste TCP. No se deben interpretar como una comparación directa de velocidad. El tiempo de cada petición excluye el inicio de sesión; la tasa global incluye la preparación y el cierre de los clientes. El objetivo de laboratorio de cero errores y percentil 95 menor a 1000 ms no constituye un SLA de producción. No se midieron cargas sostenidas, escrituras masivas ni todos los reportes.

Para repetir: `scripts/Medir-Rendimiento.ps1 -Registros 10000 -Iteraciones 20`. El proceso crea un esquema Oracle bloqueado y una base MongoDB con nombres exclusivos y marcadores, ejecuta la carga y elimina únicamente esos destinos temporales y sus cuentas sintéticas. Compara huellas completas de las bases originales antes y después. Si el origen cambia durante la ejecución, no publica el resultado como comparable.

Las conexiones web Oracle se reutilizan mediante pools acotados a ocho por función; la identidad tiene otro pool de hasta cuatro. MongoClient mantiene su pool del driver. No se atribuye una mejora porcentual porque no se realizó una comparación equivalente antes/después.

## Evidencias y corte académico

- `evidencias/operacion_pruebas_final.log`: conjunto de integración completo.
- `tests_web/test_identity.py`: permisos, cambio inicial, revocación, protección del último administrador, expiración y persistencia del límite de intentos.
- `tests_web/test_integrity.py`: referencias anidadas inexistentes, corrección con versión e historial, errores de revisión y carrera entre alta documental y baja del destino.
- `evidencias/operacion/`: escenarios Chrome, capturas y reinicio real conservando sesión.
- `evidencias/rendimiento/resultado.json`: mediciones y comprobación del origen.

El ZIP académico y los documentos generados previamente son un corte anterior a esta versión; no se modifican silenciosamente ni acreditan estas nuevas funciones. Los respaldos nativos certificados de negocio siguen siendo utilizables, pero no contienen el esquema nuevo de identidades. Las identidades y los eventos de seguridad requieren una copia privada de `TELECOM_AUTH_OWNER`; no se deben incorporar verificadores de contraseñas o sesiones al paquete público académico. Al instalar desde el paquete anterior, se reconstruyen las cuentas nuevas con la preparación indicada y contraseñas iniciales nuevas.

Referencias técnicas: [pooling de python-oracledb](https://python-oracledb.readthedocs.io/en/stable/user_guide/connection_handling.html), [scrypt en Python](https://docs.python.org/3.13/library/hashlib.html#hashlib.scrypt) y [alcance de $lookup en MongoDB](https://www.mongodb.com/docs/manual/reference/operator/aggregation/lookup/). Las mediciones y garantías descritas arriba provienen de las pruebas locales del proyecto.
