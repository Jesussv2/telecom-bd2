# Respaldo coordinado y recuperación de Telecom

Alcance: puntos 1 y 2 de la fase 7. Respalda la versión web y comprueba su recuperación en destinos nuevos; conserva los respaldos históricos. La base independiente de comparación de escritorio no forma parte de este corte.

## Uso

Última verificación: 9 de noviembre de 2026, corte de las 10:28–10:30 a. m. de Lima. Paquete privado `operativo_20261109T152852Z_08b5fa8ec39b`; diecinueve tablas Oracle, siete colecciones MongoDB, 900 registros de negocio y cuatro identidades. Recuperación, 27 solicitudes API, carga del HTML compilado, 14 denegaciones en motores y 15 pruebas del protocolo aprobadas. También pasó el ensayo de fallo de exportación. Se retiraron las veinte cuentas y cuatro bases creadas durante los ensayos y todos sus archivos temporales en claro. La web principal terminó disponible. Certificado: `evidencias/correcciones_recuperacion/resultado.json`.

Desde la carpeta del proyecto, ejecutar `Respaldar-Recuperar.cmd`. También se puede usar:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Recuperacion-Operativa.ps1
```

Requiere Oracle y MongoDB disponibles, el perfil local de administración, el entorno Python web y las herramientas nativas de MongoDB. La web se pausa y se reinicia si estaba activa. No detiene los motores ni la versión de escritorio; `fsync` bloquea temporalmente todas las escrituras de esa instancia MongoDB, incluidas otras bases locales. Evitar otros trabajos durante la operación.

El resultado público aparece en `evidencias/correcciones_recuperacion/<ejecución>`. Solo se acepta `VERIFICADO`, con origen intacto, liberación de bloqueos y eliminación de destinos temporales. Un archivo cifrado existente o una exportación terminada no constituyen por sí solos una certificación de recuperación.

Para repetir exclusivamente la recuperación de un paquete existente:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Recuperacion-Operativa.ps1 -Restaurar "RUTA_COMPLETA_DEL_PAQUETE"
```

En el mismo usuario y equipo usa la clave protegida por Windows. Para comprobar la vía independiente de DPAPI, agregar `-Clave "RUTA_COMPLETA_DE_LA_CLAVE.key"`. El parámetro recibe una ruta, nunca el contenido de la clave.

## Qué se conserva

- Oracle: doce tablas de negocio, catálogos y auditoría de `TELECOM_OWNER`, junto con las siete tablas de `TELECOM_AUTH_OWNER`. Data Pump conserva datos, restricciones, índices e identidades.
- MongoDB: seis colecciones de negocio y auditoría, con documentos BSON, tipos, validadores e índices. Usuarios y roles se capturan aparte de los documentos.
- Identidades: nombres de usuario, nombres visibles, permisos, estado, obligación de cambiar contraseña, parámetros de scrypt y verificadores. Los verificadores permanecen dentro del archivo cifrado.
- Configuración: credenciales locales descifradas únicamente en memoria, configuración de conexiones web, archivos de configuración de los motores y clave del replica set. No se publica el contenido.
- Código: archivos versionados del proyecto, implementación de recuperación y compilación de la interfaz. Se ensaya la aplicación desde la copia extraída de ese archivo, usando las dependencias ya instaladas.

Las sesiones, intentos de acceso y leases de trabajos se incluyen para comparar primero la copia exacta del corte. Después se vacían únicamente en el destino recuperado. Las personas deben volver a iniciar sesión. Las cuentas y sus contraseñas de aplicación se conservan; las contraseñas técnicas de conexión del destino se generan de nuevo.

## Corte entre motores

Se adquieren bloqueos Oracle `SHARE NOWAIT` en las diecinueve tablas y un bloqueo de escritura `fsync` de MongoDB. Se comprueba el rechazo de un bloqueo de escritura desde otra conexión Oracle sobre negocio e identidades. Con ambos motores inmovilizados se obtiene un SCN y se exportan los dos esquemas con ese mismo SCN, MongoDB y la configuración. Se contrastan datos y permisos antes y después. Se registran el comienzo y el fin del intervalo estable.

La garantía corresponde a ese intervalo de mantenimiento y a los objetos incluidos. No implementa una transacción distribuida ni repara inconsistencias que existieran antes del corte. No se deben cambiar configuración, permisos ni esquema mediante herramientas administrativas durante la captura. Oracle documenta [FLASHBACK_SCN en Data Pump](https://docs.oracle.com/en/database/oracle/oracle-database/21/arpls/DBMS_DATAPUMP.html); MongoDB explica el [bloqueo de escrituras para respaldos consistentes](https://www.mongodb.com/docs/database-tools/mongodump/mongodump-examples/).

## Protección y ubicación

El paquete está en `exportaciones/operativos_privados/operativo_<fechaUTC>_<identificador>` y contiene:

- `respaldo.aes`: archivo completo cifrado con AES-256-GCM.
- `manifiesto.json`: índice, SCN y hash del archivo cifrado. El índice también queda autenticado por AES-GCM.
- `clave.dpapi.xml`: copia de la clave protegida para el usuario y equipo Windows actuales.

La clave transferible está separada, en `%USERPROFILE%\BD2-Tools\config\recovery-keys\<identificador>.key` —o el equivalente bajo `TELECOM_RUNTIME_ROOT`—. La carpeta limita su acceso al usuario actual. Los archivos temporales en claro se crean en `BD2-Tools\recovery-staging`, fuera de OneDrive, y se eliminan al completar correctamente la operación. Si una prueba falla, puede quedar su área privada para diagnóstico; revisar el resultado antes de retirarla.

Guardar otra copia del paquete en el medio de respaldo elegido y guardar la clave transferible en un medio separado y protegido. Esta operación no acredita una copia externa: debe realizarse físicamente. No subir las claves, el paquete privado ni los perfiles de configuración como material académico o a Git. El repositorio excluye esos elementos.

El cifrado y descifrado con la clave transferible se comprueban localmente. El ensayo en otro equipo, con instalación desde cero y posterior puesta en servicio, permanece pendiente en H15. Los archivos de configuración contienen rutas del equipo de origen; se conservan como referencia privada y no se aplican automáticamente sobre una instalación distinta.

## Qué comprueba la restauración

Los límites de esta implementación son 128 MiB por archivo Oracle leído del servidor y 256 MiB por archivo comprimido y su expansión. Corresponden al volumen comprobado de este proyecto; un crecimiento que supere esos límites requiere adaptar el flujo de lectura y cifrado.

Antes de abrir una conexión administrativa se autentica y valida todo el paquete. Se rechazan archivos alterados, claves incorrectas, rutas inseguras, duplicados, nombres incompatibles con Windows e inventarios incompletos.

Cada ensayo crea nombres aleatorios propios: cinco cuentas `BD2_R_<identificador>_*` y una base `telecom_recovery_<identificador>`. Rechaza cualquier destino existente. Importa negocio e identidades con `REMAP_SCHEMA`, y MongoDB con remapeo de nombres. Nunca importa sobre `TELECOM_OWNER`, `TELECOM_AUTH_OWNER` ni `telecom_operaciones`.

Se comparan hashes de todas las filas y documentos y la estructura semántica: columnas, claves, restricciones, índices, validadores y relaciones dentro del destino. Se reproducen los grants de las cuentas operativas y los roles MongoDB. Los propietarios de la copia permanecen bloqueados y se omiten deliberadamente los permisos del directorio de exportación.

La aplicación recuperada comprueba disponibilidad de sus cinco dependencias, autenticación, lectura de ambos motores, expediente integrado, altas, edición, bajas, rechazo de escrituras del lector, conflicto de versión, auditoría en ambos motores y persistencia de sesiones al abrir otro almacén de identidades. Las pruebas de acceso utilizan cuentas sintéticas en la copia; la igualdad de los datos de identidad verifica la conservación de las cuentas originales sin solicitar contraseñas personales.

Al terminar, compara nuevamente los datos de negocio, verifica que el origen y sus permisos no cambiaron y elimina únicamente las cuentas, base y archivos temporales creados por ese ensayo. Se conserva el respaldo cifrado y el resultado público. El ensayo no cambia la aplicación principal a las bases recuperadas.

## Interrupciones

Para ensayar un error inmediatamente después de adquirir los bloqueos, usar `Recuperacion-Operativa.ps1 -ProbarFallo`. Solo se acepta `FALLO_CONTROLADO_VERIFICADO`: comprueba el desbloqueo real de ambos motores y la igualdad del origen. No genera un paquete válido ni sustituye el ensayo completo.

Los errores normales ejecutan la liberación de bloqueos y el reinicio de la web mediante bloques de cierre. Si se cierra a la fuerza el proceso o se apaga Windows durante el corte, comprobar el estado antes de iniciar otra operación: los bloqueos de tabla Oracle desaparecen al cerrarse la conexión, pero un bloqueo `fsync` puede requerir intervención administrativa. No desbloquear una operación ajena ni borrar `recovery.lock` sin comprobar que su proceso terminó.

El resultado público identifica los destinos creados por cada intento. La limpieza debe limitarse a esos nombres y al temporal del mismo identificador. Los intentos fallidos no sustituyen una certificación previa.
