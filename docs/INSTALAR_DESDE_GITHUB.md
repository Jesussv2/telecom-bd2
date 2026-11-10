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

Una instalación nueva tiene 30 registros por entidad; GitHub no copia los 60 por entidad ni las cuentas del equipo de origen. Para recuperar la muestra vigente se requieren las exportaciones académicas Oracle/MongoDB, las herramientas Data Pump y MongoDB Database Tools, y el procedimiento de [respaldos](../RESPALDOS_Y_RESTAURACION.md).

La recuperación debe hacerse primero en destinos separados y compararse; no importar encima de una base nueva o existente sin planear su activación. El respaldo operativo con identidades es privado, requiere su clave transferible separada y sigue [RECUPERACION_OPERATIVA.md](../RECUPERACION_OPERATIVA.md). Un `credentials.xml` cifrado para otro usuario/equipo Windows no sustituye ese procedimiento.

## Registrar H15

Guardar versiones y resultados reales: instalación, disponibilidad de los cinco accesos técnicos, ingreso personal con cambio de clave, CRUD aislado, reportes, auditoría, reinicio y restauración comparada. Ejecutar la batería local indicada en `INSTALACION_WINDOWS.md`. La fecha, el equipo y los fallos deben corresponder al ensayo que realmente se haga.

El escritorio activo se prepara aparte siguiendo [COMPARACION_ESCRITORIO.md](../COMPARACION_ESCRITORIO.md). La referencia de sus trece archivos originales está disponible en `referencias/escritorio_original/`, sin depender de respaldos privados.
