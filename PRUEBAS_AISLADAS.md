# Validación aislada del proyecto

La integración utiliza Oracle y MongoDB reales en destinos nuevos por ejecución. Las cuentas de la demostración no se utilizan para ejecutar casos de prueba.

## Comando principal

Desde la raíz del proyecto, con los motores iniciados y el entorno local preparado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1
```

El comando compila la web, comprueba dependencias Python, ejecuta las pruebas web y de escritorio con muestras controladas de 30 y 60 registros por entidad y realiza recorridos en Chrome. Las dependencias existentes del entorno local incluyen Python con Tkinter, Node, Chrome y Playwright. `BD2_PLAYWRIGHT` permite indicar otra instalación de Playwright.

Opciones para comprobar un cambio acotado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1 -Muestra 30
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1 -Muestra 60 -SinNavegador
```

Las entradas anteriores `Probar-Web`, `Probar-Aplicacion`, `Probar-Navegador-Web`, `Probar-Auditoria-Web`, `Probar-Formularios-Web` y `Probar-Reportes-Web` delegan en este comando. Ahora comprueban el conjunto completo con aislamiento.

## Separación y permisos

- Cada ejecución genera un identificador aleatorio y cinco usuarios Oracle `BD2_T_<ID>_*`: propietario comercial, operador, lector, propietario de identidades y cuenta de acceso a identidades. Los propietarios permanecen bloqueados para inicio de sesión.
- MongoDB utiliza exclusivamente `telecom_test_<ID>`, con sus propios usuarios y permisos. El operador puede insertar auditoría pero no editarla ni eliminarla; el lector carece de permisos de escritura.
- Los esquemas de la aplicación admiten configuración mediante `TELECOM_ORACLE_SCHEMA` y `TELECOM_AUTH_SCHEMA`, con identificadores validados. Los valores predeterminados siguen siendo los de la demostración.
- Las clases de integración rechazan ejecución directa sin la configuración completa del ejecutor. Las pruebas puras con datos simulados o SQLite siguen siendo independientes de Oracle y MongoDB.
- Antes de ejecutar los casos se comprueba que la cuenta de pruebas no puede leer los datos de demostración de ninguno de los motores.
- Las contraseñas temporales se generan en memoria y no se escriben en los manifiestos. Las claves administrativas de preparación se retiran del entorno de los procesos hijos de pruebas y navegador; las herramientas de preparación requieren las credenciales administrativas locales existentes.

La web de demostración se pausa durante la comparación de origen. Así se pueden contrastar también sesiones, auditoría y secuencias, que de otro modo podrían cambiar por una consulta o por el trabajo periódico. Se reinicia al finalizar o si falla la validación. Los motores permanecen iniciados.

## Datos y cobertura

La muestra inicial procede del modelo peruano reproducible. El conjunto de 60 crea una segunda copia con claves y referencias diferentes. Las expectativas de búsqueda y agregación se calculan a partir de los datos preparados para la prueba, sin consultar el resultado del mismo endpoint para fabricar la respuesta esperada.

La paginación recorre todas las páginas y comprueba ausencia de duplicados y orden. Un caso adicional prepara subconjuntos de 0, 1, 24, 25, 26, 60 y 61 clientes para cruzar límites de página.

Los recorridos nuevos de navegador comprueban acceso, lectura de los 15 módulos, validación obligatoria y CRUD de un cliente desde la interfaz, reportes, adaptación de ancho y permisos de consulta. Se ejecutan en un proceso aparte en `127.0.0.1:5173`; un puerto ocupado produce un fallo y no provoca el cierre del proceso ajeno.

Los recorridos visuales anteriores se conservan y exigen el mismo entorno aislado. Algunos mantienen expectativas de versiones anteriores de la interfaz; no se incluyen todos en la validación principal ni se presentan como aprobados por el nuevo recorrido.

## Evidencias y limpieza

Cada ejecución escribe una carpeta nueva en `evidencias/pruebas_aisladas/` con:

- Resultado general, nombres de destinos y códigos de salida.
- Logs de las suites web y escritorio y del servidor de navegador cuando se utiliza.
- Instantáneas del origen antes y después: conteos y hashes de tablas, auditorías, identidades, sesiones, permisos y secuencias; no contienen sus valores originales.
- Resultado y capturas del recorrido de navegador.

La limpieza elimina exclusivamente los usuarios que ese objeto de ejecución creó y la base MongoDB derivada de su identificador. También elimina los usuarios y el rol MongoDB temporales. Un fallo de limpieza impide declarar la ejecución verificada.

Si el proceso termina abruptamente por cierre del equipo, pueden quedar destinos temporales. Sus nombres constan en la evidencia cuando se alcanzó su escritura; no se deben reutilizar ni borrar destinos basándose solamente en una coincidencia parcial de nombre. Primero se revisan sus propietarios y la ejecución que los creó.

## Punto previo de recuperación

Antes de estas modificaciones se creó una copia del código y de la versión original de escritorio, además del corte Git `040dd30`. Se generó un respaldo nativo de los datos vigentes y se verificó su restauración en destinos separados:

`exportaciones/entrega_20261108T000403Z_d95d79`

Ese respaldo contiene los 900 registros de negocio actuales y su alcance auxiliar documentado. El exportador todavía no incluye el esquema de identidades; H03 permanece abierto. La copia de configuración privada usa la protección DPAPI del perfil Windows y depende del usuario/equipo: no acredita recuperación en una máquina nueva ni una copia fuera de este equipo.
