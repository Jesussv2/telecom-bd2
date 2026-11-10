# Impeccable en Telecom

Skill instalada para este proyecto en `.agents/skills/impeccable/` mediante la herramienta oficial skill-installer de Codex.

- Fuente: https://github.com/pbakaus/impeccable
- Versión de skill y motor comprobada: **4.8.0**.
- Commit instalado: `687bc381bc9091bf252c0a05303640561014a425`.
- Archivo principal: `.agents/skills/impeccable/SKILL.md`.
- Lanzador Windows: `.agents/skills/impeccable/scripts/impeccable.cmd`.
- Comprobación realizada: `impeccable.cmd --version` devolvió `4.8.0`.

La instalación agrega herramientas e instrucciones de diseño. No cambia por sí misma los componentes, estilos, datos, permisos o servicios de la aplicación. No se agregaron hooks automáticos a la configuración de Codex.

## Uso

En el siguiente mensaje del proyecto se puede solicitar, por ejemplo:

> Usa $impeccable para revisar la legibilidad, jerarquía y accesibilidad de la interfaz actual de Telecom. Presenta primero los hallazgos y conserva los flujos y la funcionalidad existentes.

Para un cambio concreto:

> Usa $impeccable para mejorar la jerarquía visual del dashboard, manteniendo las cifras reales y los accesos actuales.

En cada tarea se debe leer el SKILL.md instalado y seguir el flujo correspondiente. La preparación de PRODUCT.md y DESIGN.md pertenece a los pasos de contexto y documentación de la skill; esos archivos no se crearon como parte de esta instalación.

## Fuentes locales para preparar el contexto

- `VERSION_WEB.md`: interfaz web, comparación con escritorio y componentes existentes.
- `OPERACION_WEB.md`: identidades, permisos, sesiones, consistencia y alcance de las mediciones.
- `DATOS_PERU.md`: carga sintética, contexto peruano y ampliación de registros.
- `web/src/App.tsx`: navegación y estructura del producto.
- `web/src/index.css`: estilos vigentes que deben inspeccionarse antes de proponer cambios.
- `web/src/Select.tsx`, `web/src/ReferenceSelect.tsx` y `web/src/Dossier.tsx`: selectores y expediente existentes.

Estas fuentes describen el estado del proyecto. Una propuesta de rediseño debe distinguir los hechos implementados de las decisiones visuales que todavía deban acordarse.
