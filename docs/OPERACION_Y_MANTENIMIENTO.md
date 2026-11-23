# Operación y mantenimiento de Telecom

## Inicio, estado y parada

`Abrir-Web.cmd` impide dos arranques simultáneos y espera que estén disponibles Oracle, MongoDB e identidades. Cuando no hay servidor activo, intenta iniciar las bases antes de arrancarlo. Abrir un puerto no se considera suficiente. Si el servidor ya responde pero tiene una base detenida, consultar `Estado-Web.cmd` e iniciar los motores con `Iniciar-Entorno.cmd`; no se crea otro servidor encima del existente. `Estado-Web.cmd` presenta el estado y la referencia del último fallo. `Detener-Web.cmd` detiene el supervisor registrado y su servidor; mantiene encendidas las bases. Para detener también los motores se conserva `Detener-Entorno.cmd`.

El supervisor reinicia únicamente su servidor hijo si termina inesperadamente. Admite cinco reinicios en cinco minutos, con espera creciente de 1 a 30 segundos. Al agotar el límite deja estado `failed` para revisar la causa. No modifica datos ni reinicia los motores. La parada normal solicita cierre cooperativo; después de 30 segundos, la alternativa de Windows termina exclusivamente su grupo de procesos. Los archivos de bloqueo impiden otra instancia; un bloqueo antiguo solo se retira cuando los procesos registrados ya no existen y coinciden proyecto e identificador.

Windows cierra también ese grupo privado si termina abruptamente el supervisor, evitando servidores huérfanos, mediante [Job Objects con cierre del grupo](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects). No se ha instalado un servicio de Windows ni arranque automático al iniciar sesión.

La recuperación conserva sesiones válidas porque se almacenan en Oracle. Las sesiones siguen sujetas a expiración, inactividad y revocación por cambios de cuenta. No se reintentan escrituras automáticamente después de una caída: consultar el registro y su historial antes de repetir una operación cuyo resultado se desconozca.

## Disponibilidad

- `/api/health`: indica que el proceso responde. No certifica las bases.
- `/api/status`: estado público resumido de las dependencias (`ok`) y estado general de la revisión de consistencia, sin exponer identificadores de instancia, tipos de excepción ni `error_id`.
- `/api/ready`: responde 200 con ese mismo estado público resumido si están disponibles las cinco comprobaciones; responde 503 si falta alguna o el monitor está desactualizado.
- `/api/operations`: diagnóstico operativo completo (instancia, fechas, códigos/tipos de fallo y referencias de error), reservado a administradores autenticados.

Cada diez segundos se comprueba lectura Oracle y MongoDB para operador y lector, acceso al almacenamiento de identidades y soporte de transacciones MongoDB. El estado queda desactualizado después de 45 segundos sin comprobación. Se acotan los tiempos de conexión y consulta; una caída puede tardar un ciclo de comprobación más sus tiempos de espera en reflejarse. La interfaz consulta el estado cada veinte segundos y muestra las áreas afectadas con un botón para volver a consultar.

La revisión de consistencia arranca después de treinta segundos y se repite cada quince minutos. `WEB_INTEGRITY_INTERVAL=0` la desactiva; otro valor debe estar entre 60 y 86400 segundos. Un bloqueo en Oracle evita dos revisiones simultáneas. El informe se conserva en `AUTH_RUNS`; un fallo preserva la fecha del último éxito. El arranque recupera el estado del último informe persistido. Si Oracle impide guardar ese informe, el fallo permanece en el registro local de operación. El cierre permite cancelar la revisión entre consultas/documentos; no certifica consistencia global entre ambos motores.

## Registros

En el directorio del perfil:

- `logs/operations.jsonl`: cambios de disponibilidad, revisiones y fallos con fecha, tipo/código y referencia de correlación. No incluye contraseñas, cuerpos de formulario ni texto completo de excepciones. Rotación de 2 MiB y cinco copias.
- `server/supervisor.json`: proceso, servidor hijo, identificador, estado y reinicios.
- `server/server.stdout.log` y `server/server.stderr.log`: salida del servidor; rotan al reiniciar si superan 2 MiB, conservando cinco copias. No tienen un límite estricto mientras el mismo proceso sigue abierto.
- `logs/web.stdout.log` y `logs/web.stderr.log`: salida del lanzador de PowerShell, reemplazada al iniciarlo.

Los errores HTTP inesperados devuelven un mensaje general y `X-Request-ID`; esa referencia permite localizar el fallo en `operations.jsonl`. Conservar esos registros fuera de la entrega académica. No publicar el perfil ni archivos privados de exportación.

## Conservación

Cada minuto el servidor elimina únicamente sesiones expiradas o inactivas durante treinta minutos, ventanas de intentos de acceso ya vencidas y bloqueos de trabajos caducados. Conserva las sesiones activas, eventos de seguridad, informes y auditoría del negocio.

La conservación de historial se realiza mediante una operación de mantenimiento con cuenta administradora de base. La API sigue sin permiso para borrar `AUTH_EVENTS` ni `AUTH_RUNS`:

```powershell
# Solo informa: eventos de seguridad de más de 90 días e informes de más de 30 días.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Retener-Operacion.ps1

# Archiva, descifra y compara antes de retirar esos registros antiguos.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Retener-Operacion.ps1 -Aplicar
```

Revisar el plan periódicamente según el uso. No se ha registrado una tarea de Windows. La ejecución con `-Aplicar` genera archivos AES-256-GCM y clave protegida con DPAPI en `exportaciones/operacion_privada/retencion_*`. Verifica integridad y recuperación byte a byte antes de bloquear y volver a comprobar los candidatos. Si el conjunto cambia o falla el descifrado, no borra. No toca la auditoría comercial. Los archivos privados se conservan sin borrado automático; su recuperación requiere la cuenta de Windows que protege la clave. La estrategia de traslado de claves entre equipos se completa en fase 7.

## Mantenimiento del código y comprobación

`web_api/server.py` compone la aplicación; `services.py` contiene consultas y escrituras, `models.py` entradas, `security.py` permisos, `routes.py` rutas, `http.py` respuestas y cabeceras, y `operations.py` disponibilidad y trabajos. Los módulos especializados de auditoría, informes, validación e integridad se mantienen separados. La interfaz web en React/TypeScript es la única interfaz activa del proyecto (la versión de escritorio Tkinter se retiró el 10 de noviembre de 2026).

`requirements-dev.txt` fija Ruff. `web/package-lock.json` fija dependencias y Playwright local, eliminando la dependencia de una carpeta de herramientas de Codex para las pruebas principales. `pyproject.toml` aplica comprobaciones y formato a la API y módulos nuevos; no afirma cubrir todos los scripts históricos. Prettier y TypeScript revisan `web/src`. `npm --prefix web test` comprueba reglas de formulario directamente.

La comprobación habitual es `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1`. Prepara muestras aisladas de 30 y 60 registros por entidad. Incluye cortes de conexiones mediante intermediarios temporales, reinicio del servidor de prueba, persistencia de sesión, archivo cifrado con rechazo de una clave alterada y limpieza. **No apaga Oracle ni MongoDB originales**. Guarda comparación antes/después del origen y falla si cambian datos, identidades, auditoría, permisos o secuencias. `-SoloNavegador` identifica un alcance limitado y no sustituye la validación completa.

La fase 6 verificó la carga sostenida y optimizó PDF e identidades; ver `RENDIMIENTO_OPERACION.md` y `RENDIMIENTO_RESULTADOS.md`. Oracle ahora obtiene una conexión por lectura de identidad; `AUTH_MUTEX` sigue coordinando sus escrituras y SQLite mantiene su bloqueo local. Dos procesos de exportación PDF evitan retener la ejecución Python de la API y conservan la paginación y el contenido. La parada cooperativa reconoce también el lanzador Python intermedio de Windows.

Pendientes: confirmar docente y sección, primer ingreso personal de Fabrizio, instalación y recuperación completas en un segundo equipo (H15) y traslado físico del respaldo operativo cifrado y su clave a medios separados. H08 (cambio personal de Jesús y retiro de accesos compartidos) y H13 (comprobación con Narrador) quedaron cerrados el 10 de noviembre de 2026; ver `ENTREGA_ACADEMICA.md`.
