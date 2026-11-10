# Escritorio sobre una copia independiente

La web utiliza los datos operativos de Telecom. El escritorio utiliza una copia de comparación con cuentas propias: los cambios que se guardan allí no modifican la web. Se usan los mismos motores locales, con esquemas Oracle y una base MongoDB distintos; no se instalaron otros motores.

La copia inicial tiene 60 registros por cada una de las 15 entidades, 900 en total. Procede del respaldo nativo certificado y conserva claves, relaciones, índices y validadores. La preparación comprueba que los datos comerciales del respaldo coincidan con el origen antes de crear un destino nuevo.

## Uso normal

- `Abrir-Aplicacion.cmd` abre el escritorio como operador de la copia.
- `Abrir-Consulta.cmd` abre la misma copia con permisos de lectura. Los controles de escritura y los permisos de ambos motores la protegen.
- El título identifica la aplicación como **Comparación de escritorio**.
- `Abrir-Web.cmd` continúa abriendo la aplicación principal en `http://127.0.0.1:8770`.

El escritorio necesita el perfil cifrado de comparación. El arranque normal rechaza usar las cuentas o los destinos de la web; no vuelve automáticamente a ellos si falta el perfil. Las pruebas internas pueden inyectar servicios simulados o sus propios destinos efímeros.

## Comprobar o renovar la copia

```powershell
Preparar-Comparacion.cmd
```

Si existe un perfil, se reutiliza y se comprueba. Sus cambios se conservan. La verificación realiza CRUD temporal con limpieza, comprueba la consulta y prueba los widgets Tk con datos reales de la copia, sin mostrar ventanas.

Para comenzar otra comparación con una copia nueva:

```powershell
Preparar-Comparacion.cmd -NuevaCopia
```

El comando crea otros destinos, verifica el resultado y activa el nuevo perfil solo al terminar correctamente. Conserva las bases de comparación anteriores y el perfil anterior cifrado. No sobrescribe la web ni restablece silenciosamente una copia utilizada. Si cambió la muestra operativa, ejecutar primero `Respaldar-Y-Probar.cmd` para obtener un corte certificado vigente.

La preparación pausa brevemente la web para comparar los datos, auditoría, identidades, sesiones, permisos y secuencias de origen antes y después. La reinicia al terminar. Los motores permanecen activos. Antes de preparar la primera copia se comprobó que no había escritorios abiertos con la configuración antigua.

## Separación y credenciales

Oracle utiliza un propietario bloqueado y cuentas diferentes de operador y lector, bajo un identificador `BD2_D_*`. MongoDB utiliza `telecom_desktop_*`, con usuarios y roles limitados a esa base. Las claves se generan al preparar la copia y se guardan en `BD2-Tools/config/desktop.xml`, protegidas con Windows DPAPI y permisos del usuario actual.

Las verificaciones realizadas comprueban ambas direcciones: el escritorio no puede consultar ni escribir las tablas de negocio o identidades de la web, ni consultar su MongoDB; las cuentas web no pueden consultar los destinos de comparación. El lector tampoco puede escribir sobre la copia. La auditoría importada es consultable; el operador de escritorio no tiene permisos para modificarla.

La protección DPAPI depende del usuario y equipo Windows. No convierte este archivo en una configuración portable ni sustituye el respaldo operativo completo de identidades, pendiente en H03. Para otro usuario/equipo se deben preparar sus propios secretos y perfil.

## Versión original y comprobaciones

Los 13 archivos de la versión original se incluyen en `referencias/escritorio_original/codigo`, con sus hashes iniciales en `SHA256.json`. Se conservan sus bytes originales, incluidos los saltos de línea. `scripts/Verificar-Escritorio-Conservado.ps1` verifica esa referencia también al clonar desde GitHub; admite el archivo previo como alternativa en entregas antiguas. La aplicación activa sigue siendo la versión corregida.

La versión activa comparte las reglas contrato/línea y la conservación de documentos corregidas en H01/H02, y admite decimales exactos. Su escritura directa queda confinada a la comparación. La auditoría personal y las precondiciones de versión de la web mantienen su alcance sobre la aplicación principal.

Las evidencias de preparación y reutilización se conservan en `evidencias/comparacion_escritorio/`; contienen conteos, resultados y hashes, sin contraseñas. Las copias no se sincronizan automáticamente: esa separación es el comportamiento esperado para compararlas.

El servicio de escritorio reutiliza un grupo Oracle de hasta cuatro conexiones, creado al necesitarlo y cerrado al salir. Tras observar un rechazo temporal del listener durante la validación intensiva, se redujo así la apertura continua de conexiones físicas. La consulta de recursos no acreditó que se hubiera alcanzado el límite global de procesos; no se atribuye el rechazo a ese límite.
