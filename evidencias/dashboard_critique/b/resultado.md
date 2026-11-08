# Evaluación B — evidencia técnica de Home/dashboard

Responsable: `/root/dashboard_evidence_review`. Evaluación independiente, sin leer el informe A y sin compartir hallazgos hasta recibir aviso de que A terminó. No se puntuaron heurísticas ni se emitió juicio estético. Target: `web/src/App.tsx`, Home, líneas 34–44. URL: `http://127.0.0.1:8770/#/dashboard`.

## Detector determinista

Se ejecutó **una vez** desde la raíz del proyecto:

```powershell
& '.agents/skills/impeccable/scripts/impeccable.cmd' detect --json web/src/App.tsx
```

- Entrada: archivo TSX con markup, no CSS aislado.
- Exit code: **0**.
- JSON completo conservado en `detector.json`: `[]`.
- Flags totales: **0**; flags Home: **0**; flags fuera de Home: **0**.
- Reglas: ninguna (`{}`); archivos/ubicaciones/líneas señalados: ninguno (`[]`).
- Falsos positivos del detector: ninguno que clasificar.
- Este resultado es un escaneo estático limpio dentro del alcance del detector, no una certificación de accesibilidad, interacción o buen diseño. No hace falta repetirlo en síntesis.

## Navegación nativa, overlay y fallback

1. Se intentó crear una pestaña IAB nueva con `visible:true`. La herramienta devolvió **`IAB visibility is not supported in a subagent thread`**.
2. Se creó una pestaña IAB nueva sin exigir visibilidad. Abrió el dashboard **autenticado**, como Operador; no se reutilizó una pestaña del usuario ni se extrajeron credenciales/cookies.
3. La documentación de la API declara `PlaywrightAPI.evaluate` y sus variantes de locator como **read-only page scope**. No ofrece inyección mutable autorizada. Por ello **no** se intentó modificar `document.title` ni añadir `<script>` con esa API.
4. Se omitieron live-server, presentación `[Human]` e inyección. **No existe overlay confiable visible**; no se inició servidor de crítica y no se tocó el HTML del repositorio.
5. CUA produjo capturas inline y mediciones autenticadas. Se restituyó el viewport temporal, se cerró únicamente la pestaña creada y se envió `completion_summary` antes de continuar con el fallback.
6. Con autorización expresa de raíz se usó Chrome independiente/Playwright para archivar PNG y simular respuestas frontend de `/api/dashboard`. Motivos concretos: CUA no ofrece path de archivo para la captura ni interceptación de red. Este fallback no se utilizó para inyectar el detector ni para crear un overlay.
7. Se creó una cuenta efímera sin administración, exclusivamente para este navegador. Login al destino local autorizado. Las simulaciones interceptaron respuestas en ese navegador; no escribieron datos de negocio. Browser cerrado en `finally`.

Un primer intento del helper en el entorno restringido falló antes de sembrar la cuenta, con WinError 10013 al conectar a Oracle. Se repitió con autorización del entorno ampliado. Hubo dos ejecuciones exitosas: la segunda corrigió la captura móvil para esperar al final de la transición del sidebar; ambas borraron exactamente su usuario y sus sesiones. La última verificación está en `cleanup.json`: 1 sesión y 1 usuario eliminados, **0 sesiones y 0 usuarios restantes**, salida 0. No se detuvieron app ni BD.

## Capturas archivadas y datos

- `01-desktop.png`: dashboard real, viewport 1440×1000, página completa.
- `02-mobile.png`: dashboard real a 390×844, página completa, sidebar oculto tras terminar su transición. La captura conserva intencionalmente el foco de teclado de «Ver todas».
- `03-loading.png`: carga inicial con la respuesta de dashboard retenida en frontend.
- `04-error.png`: respuesta 503 simulada, mensaje de prueba amigable y Reintentar.
- `05-empty-mock.png`: respuesta válida simulada con todos los contadores en cero y `recent:[]`.
- `browser.json`: mediciones completas y resultados de estados.
- `cleanup.json`: eliminación exacta y remanentes de la última cuenta efímera.
- `detector.json`: JSON estático completo.

Se visualizaron los PNG de escritorio, móvil y error para comprobar que correspondían al dashboard y al estado anunciado. No se evaluaron otras pantallas: solo se comprobó el destino de las acciones que salen del dashboard.

## Resultados medidos

### Adaptación y tabla

En Chrome independiente, `documentElement.scrollWidth === innerWidth` en **360, 390, 768, 1024, 1280 y 1440 px**. No apareció overflow horizontal global. CUA corroboró ausencia de overflow global; sus barras nativas de desplazamiento reservan 15 px, por lo que midió 345/375/753/1009/1425 px en sus respectivos viewports.

La tabla tiene desplazamiento horizontal **local**: a 360 px, contenedor 326 px y contenido 430; a 390 px, 356/430; a 1024 px, 409/430. Esto conserva la página dentro del viewport, pero deja Estado fuera del primer encuadre móvil. No confundirlo con overflow del documento.

### Texto y contraste representativos de main

Se guardaron **44 muestras** con tamaño y colores calculados. Rango de contraste: **4.91:1–14.32:1**. Todas las muestras de texto medidas superan 4.5:1:

- h1: 28 px; `#192c3c` sobre `#f5f7fa`, **13.34:1**.
- h2 en panel blanco: 18 px, **14.32:1**.
- introducción: 15 px, **5.63:1**.
- metadatos de tarjetas y textos de panel: 13 px, **6.04:1** sobre blanco.
- enlaces: 13 o 15 px, **5.04:1** sobre blanco; el mínimo observado fue **4.91:1** sobre una fila con fondo hover `rgb(251,252,253)`.
- etiquetas Abierta/En proceso: 13 px, **6.65:1**; Cerrada: **6.15:1**.
- Consultar expediente: texto 13 px blanco sobre `#107c76`, **5.04:1**.

Limitación: muestreo de textos representativos de main, no barrido píxel a píxel de toda la app ni de todos los estados. Una lectura exploratoria CUA produjo 1.47 para botones outline porque el parser RGB interpretó erróneamente su fondo `oklab(... / 0.3)`. **Ese número se descartó: es error de medición, no fallo de contraste del producto.** El JSON archivado selecciona muestras con fondos RGB interpretables; no atribuye ese falso fallo a la UI.

### Foco, controles y métricas

Al enfocar Actualizar y pulsar Tab, el foco pasó a **Ver todas**. `:focus-visible` verdadero, outline **3 px sólido `rgb(85,184,175)`**. Se verificó una muestra de foco; no se afirma haber recorrido exhaustivamente todos los controles o usado lector de pantalla real.

Las cuatro métricas mostraron 60 clientes, 60 líneas, 40 pendientes y 14 alertas. Son elementos **ARTICLE**, sin `role`, sin `tabindex` y sin acción en el código (`App.tsx:38`). Por tanto son informativas: no hay drill-down desde Pendientes o Alertas. Esto es comportamiento confirmado, no flag del detector ni un defecto automático por sí mismo.

Los siguientes destinos se verificaron mediante clic en la pestaña CUA y lectura del estado resultante:

- Ver todas → `#/module/SOLICITUD_ATENCION`, encabezado Solicitudes de atención.
- código PE-AT-2026-0030 → `#/module/SOLICITUD_ATENCION?q=PE-AT-2026-0030`, búsqueda ya cargada con ese código.
- Gestionar solicitudes → `#/module/SOLICITUD_ATENCION`.
- Estaciones base → `#/module/ESTACION_BASE`; Antenas → `#/module/ANTENA`; Equipos → `#/module/EQUIPO`.
- Consultar expediente → `#/dossier`, encabezado Expediente de línea.
- Actualizar completó una petición real y volvió a habilitarse.

A 390 px, Actualizar, Ver todas y los cinco códigos de solicitud miden **44 px de alto**. Los tres accesos de infraestructura miden aproximadamente **110.7×132.5 px**. **Gestionar solicitudes mide 308×36 px y Consultar expediente 171.5×36 px** (`App.tsx:40,42`): quedan por debajo de la referencia táctil de 44 px del playbook. Esta observación no equivale automáticamente a incumplir el mínimo WCAG 2.2 AA de 24 px.

El gráfico usa un DIV con `aria-label="40 solicitudes pendientes de 60"`, sin rol progressbar/meter ni atributos numéricos. CUA lo expuso como contenedor etiquetado y las cantidades existen también como texto. Es una oportunidad semántica (`App.tsx:40`), no se afirma que la información sea inaccesible.

### Estados frontend

**Carga inicial lenta:** mensaje «Cargando información…» con `role=status`; Actualizar deshabilitado. Confirmado al retener la respuesta `/api/dashboard`.

**Actualización lenta con datos existentes:** las cuatro métricas siguen visibles y Actualizar queda deshabilitado. Se midió **0 elementos role=status y 0 aria-busy=true** dentro de main; el texto del botón sigue «Actualizar», sin anuncio específico de progreso. Código: `App.tsx:20–23,37`. Falta de señal dinámica confirmada, distinta de la carga inicial que sí tiene estado.

**Error simulado 503:** role=alert y botón Reintentar presentes. El retry sin interceptación recuperó el dashboard real. El retorno temprano de `App.tsx:36` elimina del main el encabezado h1 y todos los datos anteriores; se midió **0 h1**. La redacción observada en el PNG es la del mock, por lo que **no se valida ni se critica el texto de un error real del servidor**.

**Respuesta vacía válida:** cuatro métricas en 0, tabla con encabezados y **0 filas**, sin un mensaje dedicado «sin solicitudes» u orientación. El gráfico anuncia «0 solicitudes pendientes de 0». No hubo NaN ni anchura inválida, gracias a la condición del denominador (`App.tsx:39–40`).

Chrome registró **0 pageerror**. El log nativo de errores/advertencias consultado también resultó vacío. No se midió rendimiento ni se infiere ausencia total de problemas de red a partir de estos logs.

## Cierre y límites

Todos los hallazgos browser descritos corresponden a Home o a sus destinos directos; no hay flags a reclasificar fuera de Home. Se preservan JSON y PNG de evidencia. Se eliminaron los dos helpers `tmp/dashboard_critique_b.py`, `tmp/dashboard_critique_b.cjs` y su `.pyc` exacto. No se modificó ningún archivo de app/UI/negocio, ni configuración, HTML, credenciales persistentes o datos de negocio. No hubo servidor temporal que limpiar. La pestaña nativa y Chrome independiente quedaron cerrados; viewport nativo restaurado. Assessment B listo para síntesis con A después de su cierre.
