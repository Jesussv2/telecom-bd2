# Cinco mejoras aplicadas con Impeccable

Se conserva la interfaz operativa de Telecom: navegación azul oscuro, acciones verdes, fuente del sistema y flujos existentes. El informe `REVISION_INTERFAZ_IMPECCABLE.md` y su informe visual asociado son la línea base anterior, no una lista de defectos todavía sin corregir.

## Resultado

1. **Contraste.** Los textos de trabajo consumen tonos semánticos legibles, incluyendo ayudas, cabeceras y estados. El color sigue acompañado de texto.
2. **Tipografía.** Se unificaron los roles de texto: metadatos de 13 px equivalentes, cuerpo de trabajo de 15–16 px, secciones de 18 px y jerarquía diferenciada para títulos y métricas. Se conserva la familia tipográfica vigente.
3. **Menú móvil.** Dispone de estado expandido y panel asociado, botón de cierre, Escape, control de foco, devolución al botón de apertura y bloqueo de la página de fondo. Cerrado queda inerte; al ampliar a escritorio vuelve a la navegación lateral.
4. **Registros y tablas móviles.** Los 15 módulos operativos muestran fichas con datos esenciales y acciones visibles en móvil; conservan filtros, orden y paginación. Los reportes y otras tablas emplean una región enfocada con indicación de desplazamiento. Las acciones de borrado conservan su confirmación.
5. **Estilos compartidos.** Los valores comunes se concentran en `web/src/tokens.css`; las tablas reutilizan `web/src/TableScroll.tsx`. `DESIGN.md` documenta los roles y componentes. Se conservan los selectores compartidos anteriores.

## Verificación

- Compilación TypeScript/Vite aprobada, sin avisos CSS.
- Ocho escenarios específicos de las mejoras: escritorio, fichas móviles, consulta, edición, cancelación de borrado, ordenación, menú por teclado, cierre visible y adaptación de la página entre 320, 390, 768 y 1440 px.
- Ocho escenarios del expediente y siete de selectores aprobados.
- Repetición de los nueve estados del examen anterior: sin contrastes CSS calculados inferiores a 4,5:1 en los textos muestreados, sin textos menores de 12 px y sin controles detectados menores de 24 px. Escape cierra el menú.
- Detector mecánico de Impeccable sin avisos sobre los archivos cambiados examinados.

Las mediciones se hicieron en Chrome headless con móvil emulado, a partir de colores CSS y fondos opacos. No constituyen certificación WCAG completa ni prueba en dispositivo físico o lector de pantalla. Se revisaron las capturas de escritorio y móvil. No se atribuye una nueva puntuación global a partir de estas comprobaciones parciales.

Evidencias: `evidencias/mejoras_impeccable/`, `evidencias/expediente/` y `evidencias/selectores/`. No se guardaron cambios de negocio durante las pruebas. La versión de escritorio permanece conservada.
