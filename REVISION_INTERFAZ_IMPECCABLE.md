# Revisión de Telecom con Impeccable 4.8.0

## Dictamen

La interfaz tiene una estructura coherente de producto operativo: navegación estable, formularios agrupados, estados explícitos y componentes compartidos. Conviene conservarla y corregir primero legibilidad y acceso desde móvil. No se justifica un rediseño completo con la evidencia disponible.

Evaluación orientativa: **12/20**. Accesibilidad 2/4; rendimiento de interfaz 3/4; uso de tokens 1/4; adaptación responsive 3/4; integridad de implementación 3/4. Es una valoración limitada de esta revisión, no una certificación WCAG ni una medición Lighthouse. La falta de modo oscuro no se cuenta como defecto: no es un requisito confirmado.

Seis hallazgos: **1 P1, 5 P2, sin P0 observado** en los recorridos inspeccionados.

## Hallazgos

### P1 — Contraste insuficiente en textos necesarios

Ubicación: `web/src/index.css`, subtítulos `.page-heading p`, pestañas `.module-tabs` y ayudas de métricas. En Chrome, el subtítulo usa rgb(113,132,147) sobre rgb(245,247,250): **3,61:1**. Las pestañas inactivas usan rgb(132,149,164) sobre ese fondo: **2,87:1**. Ambos son texto pequeño y quedan por debajo de 4,5:1. Las ayudas de métricas también presentan contraste bajo.

Impacto: cuesta reconocer secciones, leer contexto e interpretar los indicadores. Recomendación: definir tonos semánticos de texto con contraste suficiente y aplicarlos primero a las etiquetas necesarias. Referencia: criterio WCAG 1.4.3. Comando sugerido: `$impeccable colorize`.

### P2 — Tipografía demasiado pequeña para trabajo habitual

Ubicación: `web/src/index.css`, cabeceras de tablas, `.status-pill`, `.metric > small`, ayudas y pie de página. Hay textos de 9–11 px; en móvil se reducen algunos todavía más. No se presenta ese tamaño por sí solo como incumplimiento WCAG.

Impacto: el operador necesita más esfuerzo para recorrer registros y distinguir estados. Recomendación: cuerpo de trabajo de 14–16 px, etiquetas y cabeceras cercanas a 12–14 px, conservando jerarquía y densidad razonables. Comando: `$impeccable typeset`.

### P2 — Menú móvil con comportamiento incompleto de teclado

Ubicación: `web/src/App.tsx`, estado `menu` y botón «Abrir menú». En Chrome a 390×844, abrirlo y pulsar Escape deja `class="sidebar open"`. Existe cierre por el fondo, de modo que no se clasifica como bloqueo. El botón tampoco expone `aria-expanded` ni una relación `aria-controls` con el panel.

Impacto: el estado del menú es menos claro para teclado y tecnologías de asistencia. Recomendación: Escape, estado expandido, asociación al panel y devolución de foco al botón al cerrar. Comando: `$impeccable harden`.

### P2 — Tablas móviles con información y acciones fuera de la vista inicial

Ubicación: listado de clientes, `web/src/App.tsx`, `.table-scroll`. La tabla se desplaza horizontalmente y la página no desborda, pero a 390 px solo se ven las primeras columnas y las acciones quedan a la derecha, sin una indicación explícita del desplazamiento.

Impacto: descubrir cómo consultar o editar un registro requiere explorar la tabla. Recomendación: evaluar una lista compacta en móvil o mantener identificación/acción visibles y añadir una indicación de desplazamiento. Comando: `$impeccable adapt`.

### P2 — Controles táctiles pequeños

Ubicación: botones de ordenación en cabeceras y enlaces de atención del dashboard. Se observaron botones de cabecera de unos 15 px de alto y enlaces de unos 18 px. Esto no prueba por sí solo un fallo de WCAG 2.5.8: las excepciones y el espacio entre objetivos requieren valoración adicional.

Impacto: menor comodidad y precisión en pantallas táctiles. Recomendación: ampliar la superficie interactiva hacia 44 px cuando el contexto lo permita y verificar separación mínima. Comando: `$impeccable adapt`.

### P2 — Tokens presentes, pero uso inconsistente en estilos

Ubicación: `web/src/index.css`. Existe `@theme inline`, mientras muchos textos, bordes y superficies siguen usando valores hexadecimales directos. Las ampliaciones de selectores y expediente agregan reglas al final del archivo.

Impacto: corregir el contraste o ajustar una familia de componentes exige revisar muchas reglas y facilita diferencias entre pantallas. Recomendación: consolidar tokens semánticos y registrar los componentes vigentes; preservar la identidad actual. Comando: `$impeccable extract` seguido de `$impeccable document`.

## Lo que funciona

- Navegación y lenguaje de estados consistentes con una herramienta operativa.
- Selectores compartidos y referencias buscables; conviene conservarlos.
- Formularios organizados en secciones y acciones identificables.
- Etiquetas de estado con texto: la información no depende exclusivamente del color.
- En las vistas medidas no hubo desbordamiento horizontal de toda la página ni errores JavaScript.
- Las tablas anchas tienen contenedores de desplazamiento propios.

## Evidencias y límites

Impeccable se ejecutó con el flujo `audit` sobre implementación existente. El contexto informó que faltan PRODUCT.md y DESIGN.md, lo que no bloquea esta revisión y no convierte la aplicación en un proyecto nuevo. No se generaron esos documentos ni se cambió la UI.

El detector mecánico se ejecutó sobre App.tsx, index.css, Select.tsx y Dossier.tsx: devolvió **0 avisos**. Esto no invalida los problemas medidos en el navegador. Copia de su salida en `evidencias/revision_impeccable/detector.json`.

Se inspeccionaron nueve estados en Chrome headless: inicio de sesión; dashboard, clientes, reportes, consistencia y formulario de cliente en escritorio; dashboard, clientes y reportes en móvil emulado. Escritorio 1440×1000; móvil 390×844. Capturas y mediciones en `evidencias/revision_impeccable/`. Los ratios se calcularon desde colores CSS y fondos opacos de los elementos; no son una lectura de píxeles ni un análisis de todos los estados superpuestos.

No se probó un dispositivo físico, lector de pantalla, todas las rutas administrativas, zoom 200 %, una batería completa de gestos táctiles ni carga sostenida. El bundle JS actual es de 423 674 bytes sin comprimir; no se midieron Core Web Vitals en esta revisión. Las pruebas funcionales y de rendimiento previas son evidencia aparte.

No se guardaron cambios de negocio. La aplicación ya estaba iniciada y se dejó funcionando.

## Orden recomendado

1. `$impeccable colorize` y `$impeccable typeset`: contraste y tipografía.
2. `$impeccable harden` y `$impeccable adapt`: menú, tablas y objetivos táctiles.
3. `$impeccable extract` y `$impeccable document`: sistema compartido.
4. `$impeccable polish`: pasada final; repetir `$impeccable audit` para comparar con este corte.

Los grupos se pueden abordar por separado o juntos. Este informe documenta hallazgos, no autoriza ni acredita su corrección.
