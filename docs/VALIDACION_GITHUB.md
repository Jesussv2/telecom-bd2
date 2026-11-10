# Comprobación previa a GitHub — 10 de noviembre de 2026

Se clonó localmente el commit `b6101058e1d6809977aaf47f433e773090129494` con `git clone --no-hardlinks`, sin copiar archivos ignorados, respaldos ni perfiles privados. No se creó un repositorio remoto ni se publicó código. Los cambios posteriores de esta preparación actualizan documentación, informes y la lista de pruebas del workflow; no cambian la aplicación.

Este informe describe ese corte inicial de preparación. La opción **Instalar con respaldo**, incorporada posteriormente, cambia el instalador; sus resultados están en [la guía actualizada](INSTALAR_DESDE_GITHUB.md) y en [su comprobación real](validacion_instalar_respaldo.json). Las cifras de pruebas y archivos que siguen corresponden al clon inicial, no a todas las revisiones posteriores.

## Resultados

- **29 pruebas Python correctas**: identidades, bloqueo de material privado en entregas, preparación del repositorio y protocolo de recuperación. Las pruebas de recuperación usan destinos y conexiones simulados; no restauraron motores reales.
- **3 pruebas de formularios correctas**.
- **Ruff y formato correctos**: 49 archivos incluidos en su configuración.
- **Interfaz correcta**: instalación limpia con `npm ci --ignore-scripts`, tipos, Prettier y compilación Vite. npm informó cero vulnerabilidades en esa ejecución; no equivale a una auditoría de seguridad permanente.
- **13 archivos originales del escritorio verificados** desde el clon con Windows PowerShell y sus hashes SHA256; no se necesitó el ZIP privado ni la evidencia local antigua.
- **Revisión de fuentes e historial publicable sin hallazgos** por los patrones implementados. El clon inicial comprobó 554 archivos y 739 blobs históricos. En el equipo de origen se contrastaron además 41 patrones privados de configuración disponibles, solo en memoria. El informe [verificacion_github.json](verificacion_github.json) identifica el corte más reciente de esa revisión.
- Se comprobó que las exclusiones cubren perfiles de credenciales, `.env`, herramientas locales, dependencias instaladas, resultados nuevos, compilaciones y respaldos. Las evidencias públicas ya versionadas se conservan.
- Se revisaron visualmente las capturas versionadas del login y del formulario preparado para Fabrizio: los campos de contraseña están vacíos. No se realizó OCR general de las imágenes.

## Alcance pendiente

El clon se probó en la misma computadora, con Python 3.13 y el entorno Python ya instalado; **no se comprobó una instalación Python desde cero**. Node fue 22.14.0 y sus dependencias se instalaron de nuevo en el clon. No se iniciaron ni modificaron Oracle, MongoDB o la aplicación activa para esta comprobación.

GitHub Actions está configurado, pero **todavía no se ha ejecutado en GitHub**. Su resultado en Windows y Ubuntu se conocerá después de publicar. Se observaron avisos de deprecación de Starlette/httpx y del modo experimental de TypeScript en Node, sin fallos en las pruebas.

**H15 sigue abierto**: falta instalar en el equipo de Fabrizio, recuperar las exportaciones nativas en destinos separados, comparar datos y permisos, y registrar los resultados reales. Clonar el código no transporta bases de datos, cuentas ni credenciales.

La revisión de secretos no es una certificación: cubre patrones reconocibles y claves de configuración conocidas, no verificadores de usuarios/sesiones dentro de Oracle ni todo texto incrustado en archivos binarios. Las referencias internas de herramientas no forman parte del historial de publicación revisado; no usar un push con `--mirror`.
