# Instalar Telecom desde GitHub (forma recomendada)

Para una computadora que **todavía no tiene Telecom**, usa **`Instalar-Facil.cmd`**. El asistente reúne los pasos de preparación e instalación para que no tengas que copiar comandos de Python, Node, MongoDB ni del respaldo uno por uno.

## 1. Descargar el proyecto

Acepta la invitación al [repositorio privado](https://github.com/Jesussv2/telecom-bd2) con tu cuenta de GitHub. Si ya tienes Git, abre PowerShell normal y ejecuta:

```powershell
New-Item -ItemType Directory -Force -Path C:\Proyectos | Out-Null
Set-Location C:\Proyectos
git clone https://github.com/Jesussv2/telecom-bd2.git
```

Git puede abrir el navegador para iniciar sesión. Si la descarga falla, resuelve el acceso antes de seguir. Cuando termine:

```powershell
Set-Location C:\Proyectos\telecom-bd2
.\Instalar-Facil.cmd
```

También puedes abrir `Instalar-Facil.cmd` con doble clic desde la carpeta descargada.

**Si no tienes Git:** ejecuta `winget install --id Git.Git --exact --source winget`, completa su instalación y abre una nueva terminal antes de clonar. Si tampoco tienes WinGet, instala o actualiza **App Installer** desde Microsoft Store. Usa una carpeta local fuera de OneDrive.

## 2. Completar el asistente

1. **Requisitos:** verás qué programas están disponibles y cuáles faltan. Si faltan, escribe `SI` cuando el asistente ofrezca instalarlos con WinGet. Windows puede pedir permisos; revisa los acuerdos que muestre cada instalador.
2. **Respaldo:** selecciona `Entrega_BD2_Telecom_20261110.zip`, recibido de Jesús por separado. No está en GitHub. Déjalo comprimido.
3. **Cuenta personal:** escribe `fabrizio.castillo` y `Fabrizio Castillo Jorge`, o los datos de quien vaya a utilizar esa instalación.
4. **Espera:** el asistente valida el respaldo, inicia Docker, comprueba conflictos e instala Telecom. Al terminar abre la web.

La primera instalación descarga varios GB y puede tardar. No cierres la ventana mientras instala.

El asistente detecta Python 3.13 de 64 bits, Node/npm, Docker Desktop, MongoDB Server 8 y Database Tools. Localiza `mongorestore` y prepara el PATH **solo para su proceso**, sin pedirte editar las variables de Windows. Si tiene que instalar MongoDB Server, solicita la versión **8.3.4** al catálogo de WinGet; si no está disponible, se detiene con el error para revisarlo, sin cambiar automáticamente a otra versión mayor.

**Lo que todavía necesita tu intervención:** aceptar la invitación de GitHub, permisos/acuerdos, recibir el ZIP y completar la configuración inicial de Docker. Si Windows necesita WSL, virtualización o un reinicio, sigue [la preparación de Windows](INSTALACION_MANUAL_POWERSHELL.md#preparar-windows-y-wsl) y vuelve a abrir el asistente. No reinicia el equipo por su cuenta.

## 3. Entrar y usar Telecom

Después de la instalación:

1. Abre **`Ver-Accesos-Web.cmd`** para consultar tu clave inicial de forma privada.
2. Ingresa en [Telecom local](http://127.0.0.1:8770/) con tu usuario y esa clave.
3. Elige tu nueva contraseña directamente en Telecom.

En los siguientes días basta con abrir **`Abrir-Web.cmd`**. Usa **`Estado-Web.cmd`** para comprobar el estado y **`Detener-Web.cmd`** para apagar la web. No vuelvas a ejecutar el instalador para abrir la aplicación.

## Si aparece un error

- **Instalación o datos previos:** el asistente se detiene para conservarlos. Si Telecom ya está instalado, usa `Abrir-Web.cmd`. Un fallo anterior requiere revisar su estado; no borres perfiles, contenedores ni volúmenes para repetirlo.
- **Docker no está listo:** abre Docker Desktop, completa sus pantallas iniciales y revisa WSL/reinicios. Debe funcionar con contenedores Linux.
- **Puerto o recurso ocupado:** identifica la instalación que utiliza 1521, 27018, 8770, `bd2-oracle` o `bd2-oracle-data`. El asistente no cierra ni reemplaza esos recursos.
- **Respaldo rechazado:** verifica con Jesús que recibiste el ZIP aprobado completo. La instalación no cambia sus hashes para aceptarlo.
- **Un programa no se instaló:** resuelve el mensaje de WinGet y vuelve a abrir el asistente. Puede necesitar cerrar la terminal o reiniciar Windows.

Para revisar **solo los programas**, sin instalar, iniciar Docker ni crear perfiles:

```powershell
.\Instalar-Facil.cmd -Comprobar
```

Este diagnóstico no valida el ZIP ni acredita una instalación completa. Si no tienes respaldo y deseas empezar con **450 registros sintéticos**, elige explícitamente:

```powershell
.\Instalar-Facil.cmd -SinRespaldo
```

No uses la muestra de 450 como paso previo a la de 900: la importación del respaldo requiere una instalación nueva.

## Referencia y alcance

La [guía manual de PowerShell](INSTALACION_MANUAL_POWERSHELL.md) conserva los comandos completos, rutas personalizadas y soluciones detalladas. El asistente utiliza el mismo `scripts/Instalar-Telecom.ps1`; conserva sus comprobaciones y no importa las cuentas del equipo de origen.

La automatización se comprueba con pruebas aisladas y diagnóstico de herramientas. La instalación completa en la computadora de Fabrizio **sigue pendiente como H15**; no se considera aprobada por disponer del asistente. Para desarrollo y operación consulta [el índice de documentación](README.md).
