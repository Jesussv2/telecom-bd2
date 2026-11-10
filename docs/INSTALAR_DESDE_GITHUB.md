# Instalar Telecom desde GitHub

Este procedimiento está dirigido a una computadora Windows nueva para el proyecto. Preparar el código para clonar no cierra H15: hay que ejecutar la instalación, restauración y comprobaciones en ese equipo y registrar el resultado.

## Descargar el código

El propietario crea un repositorio privado y agrega a Fabrizio como colaborador. Fabrizio acepta la invitación con su cuenta de GitHub. Esa cuenta de GitHub y `fabrizio.castillo` de Telecom son identidades distintas.

Copiar la dirección HTTPS desde el botón Code del repositorio y clonar con Git o GitHub Desktop. No poner contraseñas ni tokens dentro de la dirección. Abrir PowerShell en la carpeta clonada. No copiar `node_modules`, entornos Python ni archivos de configuración del otro equipo.

## Preparar las herramientas

Instalar Git, Python 3.13, Node.js 22.14 o posterior con npm, Docker Desktop con WSL2/motor Linux y MongoDB Server. Iniciar Docker Desktop. La guía [INSTALACION_WINDOWS.md](../INSTALACION_WINDOWS.md) conserva los requisitos comprobados y límites.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Comprobar
```

Resolver los elementos de `problemas` antes de continuar. Abrir `Instalar-Telecom.cmd` sin argumentos hace únicamente esta comprobación. El lanzador admite los mismos parámetros que el script.

## Instalar un entorno nuevo para Fabrizio

En una computadora que no tenga ya este proyecto instalado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Preparar -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge'
```

Sin `-Directorio`, los archivos privados se crean en `%USERPROFILE%\BD2-Tools`, fuera del repositorio; los lanzadores los encontrarán en futuras sesiones. La cuenta inicial es administradora **de esta instalación local nueva**. Eso no amplía los permisos de la cuenta de Fabrizio existente en la computadora de Jesús.

La instalación configura Oracle y MongoDB, instala dependencias fijadas, compila la interfaz y arranca el servidor. Necesita Internet y tiempo para descargar la imagen de Oracle. Rechaza perfiles, contenedores o puertos en uso para no sobrescribir otros datos. Si el perfil queda en `INICIALIZANDO`, conservarlo y revisar los registros: no borrar volúmenes ni cambiar las claves para reintentar.

Consultar la clave temporal ejecutando `Ver-Accesos-Web.cmd` localmente. Entrar en `http://127.0.0.1:8770/` y cambiarla en privado. No compartir la consola de claves ni capturas de contraseñas.

Si se elige otra carpeta con `-Directorio`, establecer `TELECOM_RUNTIME_ROOT` con esa misma ruta antes de abrir los lanzadores; de lo contrario buscarán el perfil predeterminado.

## Recuperar la muestra de 900 registros

### Instalación nueva directamente con los 900 registros

Usar el código actualizado del repositorio y recibir aparte `Entrega_BD2_Telecom_20261110.zip` (corte de datos del 9 de noviembre). El instalador lee únicamente `05_Exportaciones`; no ejecuta ni instala el código histórico contenido en ese ZIP. También acepta la carpeta extraída `05_Exportaciones` y el ZIP nativo del mismo corte.

Además de los requisitos anteriores, instalar [MongoDB Database Tools](https://www.mongodb.com/docs/database-tools/installation/installation-windows/) y agregar su carpeta `bin` a PATH para disponer de `mongorestore`. La importación de Oracle utiliza la API Data Pump del servidor y el driver Python; este flujo no necesita el ejecutable `impdp`.

En una computadora sin una instalación previa de Telecom, abrir **Instalar-Con-Respaldo.cmd**, seleccionar el ZIP e introducir `fabrizio.castillo` y `Fabrizio Castillo Jorge`. La instalación también se puede ejecutar desde PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Comprobar -PaqueteRespaldo 'C:\Descargas\Entrega_BD2_Telecom_20261110.zip'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge' -PaqueteRespaldo 'C:\Descargas\Entrega_BD2_Telecom_20261110.zip'
```

Sustituir la ruta por la real. `Comprobar` solo verifica herramientas y paquete; `Instalar` prepara el perfil y ejecuta toda la instalación. No es necesario ejecutar antes la instalación de 450 registros. Para separar preparación e instalación, `-Modo Preparar` también admite `-PaqueteRespaldo` y guarda una copia verificada fuera del repositorio, vinculada al identificador de ese perfil.

Se verifica el SHA256 del inventario contra `config/respaldo_900.json` y después los tamaños y hashes de sus 19 archivos. Un respaldo diferente necesita una actualización deliberada de esa referencia; no se acepta simplemente recalcular sus hashes. Las huellas detectan diferencias respecto al corte aprobado y no son una firma digital del remitente.

La importación exige el contenedor creado por esa instalación, un esquema Oracle vacío y ninguna colección MongoDB de negocio existente. No borra ni mezcla registros, no importa cuentas del equipo de Jesús y no usa opciones de reemplazo. Después compara datos, restricciones, índices, validadores y permisos de lectura operativos, prueba restricciones con datos temporales revertidos e inicia la web. La marca `INSTALADO` se escribe solo si la web pasa su comprobación de disponibilidad. El perfil nuevo comienza con su cuenta personal administradora, que debe cambiar su clave inicial.

Consultar los resultados en `%USERPROFILE%\BD2-Tools\logs\installation\restauracion.json` y `verificacion.json`. Si falla después de crear motores, conservar los registros y el perfil: las marcas `INICIALIZANDO` o `BASES_PREPARADAS` impiden volver a importar silenciosamente. No borrar contenedores o volúmenes para reintentar. El procedimiento requiere una computadora nueva para el proyecto; no convierte una instalación ya cargada.

Esta implementación debe ensayarse además en la computadora real de Fabrizio para cerrar H15.

Comprobaciones realizadas en el equipo del proyecto: [restauración real y lectura de los 900 registros desde la API](validacion_instalar_respaldo.json) y [preparación cifrada del perfil, cuenta personal y rechazo de un ZIP inválido](validacion_perfil_respaldo.json). El ensayo real utilizó cinco cuentas Oracle y una base MongoDB temporales sobre los motores existentes: comparó datos y estructura, probó restricciones y el cambio de contraseña de una cuenta sintética, confirmó el origen intacto y eliminó esos destinos. No equivale a instalar motores desde cero ni a la prueba en otro equipo. Las pruebas unitarias de esta opción están en `tests_web/test_install_backup.py` y no necesitan motores.

### Recuperación administrativa y otros cortes

Una instalación nueva tiene 30 registros por entidad; GitHub no copia los 60 por entidad ni las cuentas del equipo de origen. Para recuperar la muestra vigente se requieren las exportaciones académicas Oracle/MongoDB, las herramientas Data Pump y MongoDB Database Tools, y el procedimiento de [respaldos](../RESPALDOS_Y_RESTAURACION.md).

Fuera del flujo de instalación nueva anterior, la recuperación administrativa debe hacerse primero en destinos separados y compararse; no importar encima de una base nueva o existente sin planear su activación. El respaldo operativo con identidades es privado, requiere su clave transferible separada y sigue [RECUPERACION_OPERATIVA.md](../RECUPERACION_OPERATIVA.md). Un `credentials.xml` cifrado para otro usuario/equipo Windows no sustituye ese procedimiento.

## Registrar H15

Guardar versiones y resultados reales: instalación, disponibilidad de los cinco accesos técnicos, ingreso personal con cambio de clave, CRUD aislado, reportes, auditoría, reinicio y restauración comparada. Ejecutar la batería local indicada en `INSTALACION_WINDOWS.md`. La fecha, el equipo y los fallos deben corresponder al ensayo que realmente se haga.

El escritorio activo se prepara aparte siguiendo [COMPARACION_ESCRITORIO.md](../COMPARACION_ESCRITORIO.md). La referencia de sus trece archivos originales está disponible en `referencias/escritorio_original/`, sin depender de respaldos privados.
