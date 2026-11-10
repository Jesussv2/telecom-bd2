# Sistema visual de Telecom

Documenta la implementación vigente después de las cinco mejoras y del rediseño del sidebar solicitado con Impeccable. Es una aplicación operativa, con navegación azul oscuro, acciones verdes y superficies claras. Se conserva Segoe UI con alternativas del sistema; no se descargan fuentes externas.

## Valores compartidos

La autoridad de los valores comunes está en `web/src/tokens.css`; `web/src/index.css` los consume. `@theme inline` conserva la conexión con Tailwind y los componentes shadcn existentes.

- `--ui-text`: texto principal y datos necesarios.
- `--ui-muted`: contexto, etiquetas, ayudas y texto secundario legible sobre superficies claras.
- `--ui-action`: acciones, selección y foco.
- `--ui-action-hover`: fondo opaco del botón principal al pasar el cursor; evita reducir el contraste del texto blanco mediante transparencia.
- `--ui-success`, `--ui-warning`, `--ui-danger`: estados con texto explícito; el color no es el único portador de información.
- `--ui-on-dark`: texto secundario de navegación y superficies oscuras.
- `--ui-page`, `--ui-surface`, `--ui-border`, `--ui-input-border`, `--ui-selected`: fondos y separadores.
- `--type-meta`: 0,8125 rem; `--type-body`: 0,9375 rem; cuerpo global: 1 rem. Secciones: 1,125 rem; subtítulos: 1,25 rem; título: 1,75 rem; métricas: 2 rem.
- `--control-height`: 2,75 rem. `--control-radius` unifica los campos compartidos.

Los colores categóricos de gráficos y superficies semánticas pueden conservar matices específicos. No se implementó modo oscuro ni se presenta como requisito del proyecto.

## Componentes e interacción

- `Select.tsx`: opciones cortas y catálogos locales buscables; conserva el valor del formulario y navegación con teclado.
- `ReferenceSelect.tsx`: búsqueda de registros en el servidor.
- `TableScroll.tsx`: tablas de reportes y consultas, región enfocada por teclado e indicación visible en móvil.
- Listados operativos: tabla en escritorio; fichas en móvil, con información esencial y acciones Ver ficha/Editar/Eliminar visibles según el rol. Se conservan filtros, orden y paginación. Eliminar sigue requiriendo confirmación.
- Menú móvil: botón con estado expandido, panel identificado, cierre visible, Escape, foco contenido y devolución al disparador. El panel cerrado queda inerte y fuera de la navegación asistida. En escritorio se mantiene la barra lateral.

## Sidebar de operaciones

`Sidebar.tsx` concentra la navegación; `sidebar.css` define sus valores y estados. El modo de esta superficie es Operate: encontrar un módulo y cambiar de tarea con pocos pasos. Se conserva la identidad del resto de la aplicación.

- Resumen general al inicio; Gestión reúne los cuatro grupos de módulos con apertura independiente de la navegación. Consultas, Control y Proyecto separan las tareas restantes.
- La selección corresponde a la ruta actual y usa `aria-current="page"`, fondo verde y un indicador discreto. El grupo de la ruta actual se abre al entrar a otro grupo. Usuarios y accesos conserva su condición de administrador.
- En escritorio la barra mide 264 px; el modo compacto mide 80 px y muestra nombres al pasar el puntero. Su preferencia se guarda localmente. Pulsar un grupo en modo compacto despliega la barra y sus módulos.
- Cabecera y perfil permanecen fijos dentro de la barra; solo la navegación central se desplaza. El perfil abre Mi cuenta, muestra nombre y permisos y admite nombres largos.
- En móvil la barra es un panel de hasta 304 px. Conserva Escape, foco contenido, cierre visible y fondo inerte. La selección de un destino cierra el panel; el botón para contraer se reserva para escritorio.
- Fondo `#102a3d`, texto `#e6eef4`, texto secundario `#afc4d3`, selección `#174c47` y foco `#6ad4c2`. Controles de navegación de al menos 44 px; submódulos de 40 px en escritorio y 44 px en móvil. Texto de 12–15 px según su función.

La compilación y nueve comprobaciones de navegador aprobaron. Se verificaron anchos de 390, 768, 1024, 1280 y 1440 px; las 23 muestras de texto visibles del sidebar expandido tuvieron un contraste mínimo de 8,20:1. Capturas y resultados en `evidencias/sidebar/`; la revisión mecánica de Impeccable no produjo hallazgos. El archivo de los 13 componentes originales de escritorio conserva sus hashes; la versión ejecutable posterior trabaja sobre una copia de datos independiente.

## Verificación

Las correcciones de formularios y consultas de la fase 4 conservan este sistema visual. Los campos de cada intervención/evidencia se agrupan semánticamente, con IDs y errores propios; se reserva espacio de retroalimentación. Las fichas resuelven las referencias y dejan el ID como dato secundario. El fondo de los modales queda inerte y se restaura el foco al cerrar. El alcance verificable y los pendientes auditivos se detallan en [`docs/FORMULARIOS_Y_CONSULTAS.md`](docs/FORMULARIOS_Y_CONSULTAS.md).

Comparar escritorio y móvil con contenido real. Medir el contraste desde colores calculados, comprobar foco y teclado y distinguir el desplazamiento de una tabla del desbordamiento de la página. Las pruebas emuladas no sustituyen un dispositivo físico o una auditoría completa con lector de pantalla.

Las evidencias de esta mejora están en `evidencias/mejoras_impeccable/`. La revisión anterior en [`docs/REVISION_INTERFAZ_IMPECCABLE.md`](docs/REVISION_INTERFAZ_IMPECCABLE.md) se conserva como corte previo; no describe el estado posterior como si siguiera sin corregir.
