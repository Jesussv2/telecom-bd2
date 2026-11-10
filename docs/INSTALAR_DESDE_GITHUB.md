# Instalar Telecom

Esta guía instala Telecom en una computadora con Windows que todavía no lo tiene. Un asistente hace casi todo por ti: revisa los programas, instala los que faltan, crea las bases de datos, carga los datos y abre la aplicación.

**Tiempo aproximado:** entre 30 y 60 minutos la primera vez. Depende sobre todo de tu conexión a Internet.

## Antes de empezar

Revisa esta lista. Si falta algo, el asistente se detendrá a mitad de camino.

- [ ] **Windows 10 u 11 de 64 bits**, con permisos para instalar programas.
- [ ] **8 GB de RAM** como mínimo y **20 GB libres** en el disco `C:`.
- [ ] **Virtualización activada** en la BIOS (la necesita Docker). Si no sabes, sigue adelante: el asistente te avisará.
- [ ] **Acceso al repositorio:** acepta la invitación a [`Jesussv2/telecom-bd2`](https://github.com/Jesussv2/telecom-bd2) con tu cuenta de GitHub.
- [ ] **El respaldo de datos:** pídele a Jesús el archivo `Entrega_BD2_Telecom_20261110b.zip` y guárdalo en Descargas. No lo descomprimas. No está en GitHub.
- [ ] **Git instalado.** Para comprobarlo, abre PowerShell y escribe `git --version`. Si da error, instálalo:

  ```powershell
  winget install --id Git.Git --exact --source winget
  ```

  Después cierra PowerShell y ábrelo de nuevo.

## Paso 1. Descargar el proyecto

Abre **PowerShell** (no hace falta como administrador) y copia estos comandos uno por uno:

```powershell
New-Item -ItemType Directory -Force -Path C:\Proyectos | Out-Null
Set-Location C:\Proyectos
git clone https://github.com/Jesussv2/telecom-bd2.git
Set-Location telecom-bd2
```

Si Git abre el navegador, inicia sesión en GitHub. Usa una carpeta como `C:\Proyectos`: **no** la pongas dentro de OneDrive ni del Escritorio sincronizado.

## Paso 2. Ejecutar el instalador

En la misma ventana de PowerShell:

```powershell
.\Instalar-Facil.cmd
```

(También puedes abrir `Instalar-Facil.cmd` con doble clic desde la carpeta `C:\Proyectos\telecom-bd2`).

El asistente avanza en cinco etapas. **No cierres la ventana hasta que termine.**

| Etapa | Qué ves | Qué tienes que hacer |
|---|---|---|
| **1/5** Programas | Una lista con `[OK]` o `[FALTA]` para Python, Node.js, Docker, MongoDB y sus herramientas | Si algo falta, escribe `SI` (en mayúsculas) para que lo instale. Acepta los permisos que pida Windows |
| **2/5** Respaldo | Una ventana para elegir un archivo | Elige `Entrega_BD2_Telecom_20261110b.zip` |
| — Tu cuenta | Te pide usuario y nombre | Escribe tu usuario (por ejemplo `fabrizio.castillo`) y tu nombre completo |
| **3/5** Comprobación | Revisa los programas y que el respaldo sea el correcto | Esperar |
| **4/5** Instalación | Descarga Oracle, prepara MongoDB, carga los 900 registros y compila la web | Esperar. Es la etapa más larga |
| **5/5** Listo | Se abre el navegador en Telecom | Seguir con el paso 3 |

**La primera vez que se inicia Docker Desktop** puede mostrar sus propias pantallas: acepta sus términos y, si pide iniciar sesión, puedes omitirlo. Si Windows pide **reiniciar** (por ejemplo, para instalar WSL), reinicia y vuelve a ejecutar `.\Instalar-Facil.cmd`: el asistente retoma desde la revisión de programas.

## Paso 3. Entrar por primera vez

1. En la carpeta del proyecto, abre **`Ver-Accesos-Web.cmd`**. Muestra tu **clave inicial**. No la compartas.
2. En el navegador, entra a **http://127.0.0.1:8770** con tu usuario y esa clave.
3. Telecom te pedirá elegir una **contraseña nueva**. Desde ese momento la clave inicial deja de funcionar.

Tu cuenta es de administrador: desde **Usuarios y accesos** puedes crear las cuentas de otras personas.

## Uso diario

No vuelvas a ejecutar el instalador. Para el día a día usa estos accesos de la carpeta del proyecto:

| Para… | Abre |
|---|---|
| Encender las bases y abrir Telecom | `Abrir-Web.cmd` |
| Saber si Telecom está funcionando | `Estado-Web.cmd` |
| Apagar Telecom (las bases siguen encendidas) | `Detener-Web.cmd` |
| Apagar todo al terminar el día | `Detener-Web.cmd` y después `Detener-Entorno.cmd` |
| Ver las claves iniciales de la web | `Ver-Accesos-Web.cmd` |

Para conectarte a Oracle o MongoDB con SQL Developer o Compass, sigue [CONEXION_BASES.md](CONEXION_BASES.md).

## Si algo sale mal

El asistente **nunca borra datos** para reintentar: si encuentra algo que no esperaba, se detiene y explica por qué.

| Mensaje o situación | Qué hacer |
|---|---|
| "Falta WinGet" | Instala o actualiza **App Installer** desde Microsoft Store y vuelve a ejecutar el asistente. |
| `[FALTA]` después de instalar programas | Cierra PowerShell, reinicia Windows si te lo pidió y vuelve a ejecutar `.\Instalar-Facil.cmd`. |
| Docker no inicia o pide WSL / virtualización | Abre Docker Desktop y completa sus pantallas. Si menciona WSL o virtualización, sigue [Preparar Windows y WSL](INSTALACION_MANUAL_POWERSHELL.md#preparar-windows-y-wsl). |
| Docker está en "modo Windows" | En Docker Desktop, cambia a **contenedores Linux**. |
| "Puerto ocupado" (1521, 27018 u 8770) | Otro programa usa ese puerto. Ciérralo o reinicia Windows y vuelve a intentar. |
| "Ya existe bd2-oracle" o "Hay una instalación previa" | Telecom ya está instalado en esta computadora. Usa `Abrir-Web.cmd`; no lo instales encima. |
| "Respaldo rechazado" | El ZIP no es el aprobado o está incompleto. Pídele a Jesús que te lo envíe de nuevo. |
| La instalación se cortó a la mitad | No borres nada. Copia el último mensaje y compártelo con el equipo. |

## Opciones del instalador

Revisar solo qué programas tienes, sin instalar nada:

```powershell
.\Instalar-Facil.cmd -Comprobar
```

Instalar **sin el respaldo**, con 450 registros de prueba (30 por tabla o colección) en lugar de los 900:

```powershell
.\Instalar-Facil.cmd -SinRespaldo
```

No uses esta opción como paso previo: el respaldo de 900 registros solo se puede cargar en una instalación nueva.

## Más detalles

- [Instalación manual con PowerShell](INSTALACION_MANUAL_POWERSHELL.md): los mismos pasos uno por uno, para cuando el asistente falla, y qué hace el instalador por dentro.
- [Conectarse a Oracle y MongoDB](CONEXION_BASES.md).
- [Índice de toda la documentación](README.md).

Las claves que crea el asistente quedan cifradas para tu usuario de Windows en `%USERPROFILE%\BD2-Tools`. No copies las de otra computadora: cada instalación tiene las suyas.

La instalación completa todavía no se ha probado en una segunda computadora. Si encuentras un paso confuso o un error, anótalo para corregir esta guía.
