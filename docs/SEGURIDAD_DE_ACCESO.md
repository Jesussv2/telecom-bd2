# Acceso e identidades — correcciones de la fase 3

La aplicación mantiene las cuentas, sesiones, límites y eventos en el esquema auxiliar de Oracle. Las credenciales de negocio de Oracle/MongoDB siguen separadas de las cuentas que utiliza cada persona en Telecom.

## Cuentas disponibles

- `fabrizio.castillo`: Fabrizio Castillo Jorge, código académico 202311375. Cuenta creada por el administrador el 10 de noviembre de 2026, con rol de operador, sin administración y con cambio inicial obligatorio pendiente. La clave inicial se introdujo directamente en Telecom y no se guardó en el proyecto ni se comunicó al agente.

- `jesus.cordova`: Jesús Cordova Cornejo, operador con administración de accesos. El titular completó personalmente el cambio inicial y volvió a ingresar el 10 de noviembre de 2026. La nueva contraseña no fue elegida ni leída por el agente.
- `lucia.demo`: Lucía Torres Vega **[DEMO]**, identidad ficticia solicitada para probar una segunda cuenta. Operadora, sin administración de accesos, con cambio inicial obligatorio. No acredita la identidad de un integrante del trabajo académico.
- `operador` y `consulta`: cuentas compartidas desactivadas el 10 de noviembre de 2026, por autorización expresa del titular. Sus sesiones fueron revocadas y el ingreso devuelve 401. Las cuentas y sus historiales se conservan; sus operaciones anteriores identifican únicamente a la cuenta compartida.

Abre `Ver-Accesos-Web.cmd` en este equipo para consultar las claves iniciales localmente. Después de cambiar una clave, la inicial deja de servir; el archivo no contiene la contraseña nueva. El administrador puede restablecer una clave temporal desde **Usuarios y accesos**. Un cambio o restablecimiento revoca todas las sesiones de esa cuenta.

Se verificaron el cambio personal y el acceso de Jesús a **Usuarios y accesos** antes de desactivar las cuentas compartidas. El administrador personal conserva la capacidad de gestionar accesos. No reactivar las compartidas para el trabajo habitual. El segundo integrante confirmado es Fabrizio; su cuenta individual ya existe y debe completar el primer cambio antes de acceder a los datos. La cuenta DEMO no la sustituye. El archivo de claves iniciales conserva valores históricos y no contiene la contraseña personal de Jesús ni la clave inicial de Fabrizio.

## Límite de intentos y eventos

Se reservan como máximo diez verificaciones fallidas o en curso por cuenta y por combinación cuenta/origen durante una ventana de 60 segundos. Un origen remoto tiene además un máximo de cien verificaciones fallidas o en curso sumando cuentas, y un origen local en loopback aplica un tope acotado de doscientas verificaciones por minuto para evitar bucles de denegación de servicio sobre `scrypt` sin interferir con el trabajo normal ni las pruebas locales. Cambiar la dirección de origen no evita el límite de la cuenta.

Cada acceso correcto descuenta exclusivamente su propia reserva; conserva los fallos anteriores, incluso los de esa misma cuenta. No reinicia el contador de otra cuenta. La ventana se identifica también por su inicio: una verificación tardía no descuenta intentos de una ventana nueva. La reserva se confirma antes del cálculo de contraseña y se coordina mediante el bloqueo persistente de Oracle. Los reinicios no borran los contadores.

Los fallos confirmados generan `ACCESO_FALLIDO`; al alcanzar el límite, `ACCESO_BLOQUEADO`. Los bloqueos repetidos se agrupan por ventana para evitar un evento por cada petición rechazada. El actor es `anonimo`, porque todavía no hay una identidad autenticada. El detalle contiene el usuario intentado acotado, la huella SHA-256 del origen y un motivo genérico. No contiene contraseña, sal, verificador, cookie ni token CSRF. La respuesta de credenciales inválidas es la misma para cuenta ausente, inactiva o clave incorrecta.

Los contadores caducados se eliminan al procesar nuevos intentos. La política de mantenimiento conserva **un mínimo de 90 días en línea y archivo privado cifrado y verificado antes de purgar**, implementada mediante `scripts/Retener-Operacion.ps1` (eventos de acceso e informes) y `scripts/retencion_auditoria.py` (retención administrativa de auditoría web). No se otorgó DELETE sobre los eventos a la cuenta de la aplicación. Los bloqueos son temporales; no desactivan permanentemente al usuario.

## Contraseñas compatibles y actualizadas

Cada fila registra `password_algorithm` y `password_params`. Las cuentas anteriores reciben metadatos de su perfil real (`scrypt`, N=16384, r=8, p=1, dklen=64) mediante dos columnas aditivas, sin cambiar su sal, verificador, permisos ni obligación de cambio inicial.

Las altas y cambios utilizan scrypt con N=16384, r=8, p=5, dklen=64 y sal aleatoria individual de 16 bytes. Es una de las opciones publicadas por [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), con memoria base aproximada de 16 MiB. `evidencias/correcciones_identidad/parametros.json` registra tres muestras secuenciales por perfil en este equipo; no constituye una prueba de carga ni una garantía de tiempo constante.

Una autenticación correcta con el perfil anterior genera una sal y un verificador nuevos y registra `ACTUALIZAR_HASH`. No fuerza al usuario a cambiar su contraseña ni revoca sesiones por el solo cambio de perfil. El cambio personal o el restablecimiento sí las revoca. Las verificaciones antiguas y actuales, incluidas cuentas ausentes, ejecutan ambos perfiles conocidos para reducir diferencias de tiempo observables. Solo se aceptan esos dos perfiles acotados: una fila manipulada no puede ordenar un coste arbitrario. Ante cambios simultáneos de la cuenta se vuelve a verificar fuera del bloqueo antes de emitir una sesión.

## Respaldo privado y migración

`scripts/Respaldar-Identidades.ps1` pausa la web si estaba activa y exporta nativamente las siete tablas auxiliares mediante Data Pump. El directorio Oracle utilizado no concede lectura/escritura a las cuentas del proyecto ni a sus roles. Los archivos temporales del servidor se retiran después de transferirlos; la copia Windows se guarda cifrada con AES-256-GCM en `exportaciones/identidades_privadas/`.

La clave de cifrado está protegida con Windows DPAPI y la carpeta restringida al usuario actual. El respaldo incluye los verificadores de contraseña y debe tratarse como privado. Se excluye del historial Git y de los entregables académicos. La copia de configuración previa a incorporar la cuenta DEMO también permanece cifrada con DPAPI dentro de esa carpeta privada.

Cada paquete se restaura en un esquema nuevo, con otro usuario auxiliar; se comparan datos, restricciones e índices. Se invalidan las sesiones y reservas de tareas del destino recuperado y se prueba acceso/permisos con una cuenta sintética. Los destinos de prueba y sus archivos se eliminan. Cada intento conserva su propio informe; un fallo posterior no reemplaza un certificado anterior correcto. La demostración original no se restaura ni sobrescribe durante esta comprobación.

`scripts/Migrar-Identidades.ps1` exige primero un nuevo respaldo restaurado correctamente. La migración comprueba que las cuentas aún coinciden con ese respaldo, agrega los metadatos, comprueba que los datos previos permanecen iguales y verifica que repetirla no agrega nada. Para instalaciones nuevas, `scripts/Preparar-Operacion.ps1` crea directamente la estructura vigente; si encuentra la estructura anterior solicita esta migración protegida.

**Límite de recuperación:** DPAPI depende del usuario y equipo Windows. Estas copias locales no prueban recuperación después de perder este equipo, ni sustituyen el corte coordinado Oracle/MongoDB, la configuración completa y la entrega final de la fase 7 (H03/H04). No hay un comando que restaure identidades encima del origen: una recuperación real debe validarse en otro destino y planear su activación.

## Verificación

Ejecuta `scripts/Validar-Proyecto.ps1` para probar ambas muestras (30 y 60 registros por entidad), el servicio de negocio, la API web y el recorrido individual en el navegador, siempre sobre destinos efímeros. Las pruebas cubren límite persistente, cuota remota y loopback, accesos concurrentes, rotación de cuenta/origen, actualización compatible, revocación, permisos y rechazo de respaldos alterados. Se compara la huella del origen antes/después y se eliminan únicamente los destinos de esa ejecución.

H08 quedó cerrado el 10 de noviembre: cambio realizado por el titular, ingreso posterior y administración comprobados, cuentas compartidas desactivadas y rechazo HTTP confirmado, sin sesiones compartidas restantes. Evidencia: `evidencias/cierre_h08_h13/h08.json` y `accesos_http.json`. El procedimiento de comprobación conserva los certificados anteriores y admite cuentas desactivadas; no prueba la clave inicial cuando la persona ya eligió su contraseña.
