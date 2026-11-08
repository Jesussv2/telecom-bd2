# Evaluación A independiente: dashboard Telecom

Fecha: 6 de noviembre de 2026. Target: `web/src/App.tsx`, función `Home`, líneas 34–44. Navegador Chrome independiente, cuenta operator sin administración, UI real en `http://127.0.0.1:8770/#/dashboard`. No se ejecutó detector ni se recibió evaluación B. No se modificó aplicación ni datos de negocio.

## Veredicto de especificidad

La identidad visual es coherente con Telecom: navegación azul petróleo, acción verde, Segoe UI, superficies claras y datos reconocibles del dominio. La composición central sigue siendo un resumen administrativo intercambiable: cuatro tarjetas equivalentes, tabla reciente, barra de reparto y acceso promocional a otra herramienta. Los datos de telecomunicaciones están presentes; la jerarquía de decisiones del operador todavía no dirige el diseño. El mayor salto sería convertir el resumen en una entrada explícita al trabajo pendiente, con inventario e histórico en segundo nivel. No necesita otra identidad ni un mapa de red decorativo.

Impresión: limpio, estable y fácil de leer en escritorio; informa mejor de lo que conduce a una tarea. El operador ve 40 pendientes y 14 eventos críticos históricos, pero debe reconstruir cómo llegar al subconjunto relevante. En móvil la composición consume altura y oculta el estado al extremo de la tabla.

## Evidencia observada

- Valores actuales: 60 clientes, 60 líneas, 60 solicitudes, 40 pendientes, 20 cerradas y 14 eventos históricos de severidad crítica. Estaciones, antenas y equipos: 60 cada uno. Son datos actuales del entorno, no cifras propuestas de un rediseño.
- `app/service.py:144–149`: pendientes suma ABIERTA/EN_PROCESO; critical cuenta eventos por severidad CRITICA, sin resolución activa ni ventana temporal; recent son cinco solicitudes por fecha de apertura descendente.
- Los cinco recientes contienen dos abiertas de prioridad baja, dos cerradas de prioridad alta y una en proceso de prioridad media. No son una cola priorizada. La API ya entrega fecha_apertura, pero Home no la muestra.
- 1440×1000: contenido total 1340 px; tarjetas y paneles superiores visibles, infraestructura y expediente empiezan en y=983.
- 1163×884, ancho del usuario: contenido total 1364 px; métricas y=206, altura175; Atención reciente y Seguimiento y=407, altura578; infraestructura/expediente y=1007. La tabla ofrece unas cuatro de cinco filas dentro de la ventana.
- 390×844: contenido total2230 px; métricas empiezan y=236; Atención reciente y=590, infraestructura y=1292, Seguimiento y=1560 y expediente y=1867. La tabla mide430 px dentro de un contenedor356 px. Estado queda parcialmente fuera del área visible; no hay indicación explícita de desplazamiento ni tabindex/rol en ese contenedor. La página completa no desborda horizontalmente: scrollWidth390.
- Recorrido pendientes: tarjeta40 es un article sin acción. `Gestionar solicitudes` lleva a `#/module/SOLICITUD_ATENCION`, con Todos los estados y60 registros, incluidas cerradas. El destino no conserva el contexto de pendientes. Ver todas lleva al mismo listado general.
- Recorrido reciente: pulsar PE-AT-2026-0030 lleva a listado filtrado `?q=PE-AT-2026-0030`, una fila coincidente; no abre directamente la ficha. Es un enlace útil y correcto, aunque añade un paso para leer detalle.
- Recorrido críticos: tarjeta14 no tiene acción. Hay que deducir Monitoreo → Eventos de red y después filtrar severidad. Monitoreo expone seis opciones hermanas. El destino inicialmente muestra todos los eventos, no los14 críticos.
- Sin errores JavaScript observados. No se ejercieron acciones de crear, editar o eliminar.

## Diez heurísticas Nielsen, escala0–4

1. Visibilidad del estado: **2**. Estados textuales y Actualizar visibles; falta momento de última consulta y confirmación legible de actualización. Al refrescar con datos existentes se conserva el contenido y se deshabilita el botón; no cambia a Actualizando ni anuncia nuevo resultado.
2. Relación con el mundo real: **3**. Lenguaje de solicitudes, líneas e inventario claro; el título Alertas críticas domina sobre el matiz histórico y el identificador Línea #30 exige traducción al trabajo real.
3. Control y libertad: **3**. Resumen accesible, enlaces previsibles, limpiar filtros en destino; no se observaron trampas. El recorrido a una solicitud pasa por un listado antes de ficha.
4. Consistencia y estándares: **3**. Sistema visual coherente, estados con texto e iconos, navegación estable. Tarjetas KPI parecen semejantes a accesos pero son informativas; infraestructura sí es interactiva.
5. Prevención de errores: **2**. Superficie de lectura sin acciones destructivas; subtítulos previenen parte de las interpretaciones. Jerarquía semántica de histórico/actual y barra verde de pendientes todavía puede inducir decisiones equivocadas. No se penalizan formularios ajenos al alcance.
6. Reconocimiento frente a recuerdo: **2**. Opciones y estados visibles en escritorio; falta fecha de apertura en una lista basada en fecha, se muestra ID interno de línea y se pierde el contexto pendiente/crítico al navegar.
7. Flexibilidad y eficiencia: **2**. Código reciente lleva a búsqueda prefiltrada y existen accesos a inventario; no hay acceso directo al conjunto pendiente ni crítico. No se observaron aceleradores de dashboard en fuente.
8. Estética y diseño minimalista: **2**. Buen contraste visual y ritmo; cuatro KPI equivalentes, repetición40/60, panel lateral estirado a578 px y CTA principal de atención por debajo de infraestructura en móvil diluyen la prioridad.
9. Reconocer y recuperarse de errores: **3**. Fuente incluye role alert y Reintentar; API de conexión da una instrucción concreta. Evaluación de fuente, sin provocar fallo de red ni observar recuperación real. No atribuir garantía exhaustiva.
10. Ayuda y documentación: **1**. Subtítulos explican qué representa cada bloque, pero no hay ayuda de tareas visible ni explicación contextual de cómo pasar de número a trabajo.

**Total23/40, aceptable (57,5%).** Operate: las diez heurísticas aplican; no hay n/a. Es una estimación de diseño cualitativa, no una auditoría completa de accesibilidad.

## Fortalezas

1. Base visual madura para una aplicación operativa: tipografía de sistema, jerarquía de títulos, paleta controlada y sidebar estable. Conviene conservarla y rediseñar el contenido central.
2. Estado y prioridad cuentan con texto; el significado no depende solo del color. La aclaración Eventos históricos registrados ya existe y evita prometer monitoreo en vivo.
3. El enlace de código reciente lleva correctamente a su registro filtrado. Infraestructura enlaza a sus módulos y el expediente tiene una explicación concreta de utilidad.

## Cinco problemas prioritarios

### P1 — Los números que piden atención no llevan a ese trabajo

Qué: 40 pendientes no es un acceso y Gestionar solicitudes abre las60 de todos los estados;14 críticos carece de acceso. Por qué: al operador se le da una señal pero se le exige recordar el módulo y reconstruir el filtro. Es el fallo operativo principal. Arreglo: acción principal Ver40 pendientes, conservando ABIERTA+EN_PROCESO y el contexto al entrar; enlace Ver14 eventos críticos históricos con severidad CRITICA. Implica añadir soporte de parámetros/filtros en navegación del listado: la implementación actual solo consume q inicialmente, por lo que no basta con cambiar el texto del botón. Sugerencia: impeccable clarify/layout.

### P1 — En móvil se oculta el estado y se posterga la gestión

Qué: tabla430 dentro de356 px; Estado sale a la derecha sin pista de desplazamiento. Gestionar solicitudes está en el tercer bloque tras toda la tabla y el inventario, con Seguimiento empezando en y1560. Por qué: el operador puede leer prioridad Alta sin alcanzar visualmente Cerrada, y no encuentra una acción inmediata desde el resumen de pendientes. Arreglo: fichas móviles con código+estado en primera fila y prioridad/fecha visibles; CTA de pendientes antes de actividad y de inventario. Si se conserva tabla, usar el componente accesible TableScroll ya documentado, indicación visible y región enfocada por teclado. Sugerencia: impeccable adapt.

### P2 — La jerarquía da el mismo peso al inventario y a la atención

Qué: los cuatro KPI tienen el mismo formato;40/60 se repiten en Seguimiento y su panel estira hasta578 px por la altura de la tabla. Infraestructura y expediente quedan y1007 en la ventana del usuario. Por qué: se gasta espacio sin señalar qué revisar primero; el CTA verde más marcado del contenido es Consultar expediente, debajo del primer pliegue. Arreglo: cabecera compacta, bloque dominante Atención pendiente, reparto de estados integrado y resumen secundario de base comercial/red; reducir la tarjeta de expediente a acceso utilitario. Sugerencia: impeccable distill/layout.

### P2 — La actividad reciente no muestra el criterio que la ordena

Qué: se anuncia últimas por fecha pero no se ve la fecha, la línea se identifica como #30 y el código abre otro listado. Dos de cinco registros ya están cerrados; ello es correcto para actividad reciente. Por qué: el usuario no sabe cuán reciente es ni puede interpretar la relación con lo pendiente; puede confundir prioridad alta histórica con tarea actual. Arreglo: mantener título Últimas solicitudes abiertas o Solicitudes recientes con subtítulo por fecha de apertura; añadir fecha_apertura, mostrar estado junto al código y aclarar que incluye cerradas. Ofrecer Ver ficha y, si existe resolución de la relación, número de línea/expediente; no renombrar esta lista como cola urgente. Sugerencia: impeccable clarify.

### P2 — La semántica de alarma y de progreso supera la evidencia disponible

Qué: Alertas críticas se percibe primero como emergencia actual aunque el texto secundario diga histórico; la barra verde llena representa pendientes, no avance completado; no se indica fecha de consulta. Por qué: transmite urgencia y éxito con convenciones que no coinciden del todo con los datos. Arreglo: renombrar Eventos críticos históricos o Eventos críticos registrados con Histórico visible; usar reparto Pendientes40/Cerradas20 sin metáfora de progreso verde y añadir Última consulta: hora local al recibir respuesta. No es fecha de actualización de la base. No introducir tendencia, SLA, cobertura ni salud de red en vivo. Sugerencia: impeccable clarify/colorize.

## Carga cognitiva

**Moderada: tres de ocho criterios fallan.**

- Falla foco único: inventario, atención, histórico y expediente compiten sin acción operativa dominante.
- Aprueba chunking: cuatro KPI y tres tipos de infraestructura; agrupación temática reconocible.
- Aprueba agrupación: paneles, títulos y proximidad consistentes.
- Falla jerarquía: los KPI equivalentes preceden a la decisión pendiente y la gestión baja a tercer bloque móvil.
- Aprueba una decisión a la vez: no hay modal obligado ni formulario múltiple en el dashboard.
- Aprueba mínimas opciones dentro de los bloques principales: tres destinos de infraestructura y una acción por panel. Excepción concreta del recorrido: Monitoreo despliega seis opciones hermanas; cinco códigos recientes son cinco destinos, pero corresponden a la tarea coherente elegir una solicitud, no a cinco decisiones diferentes.
- Falla memoria: hay que recordar40 pendientes/14 críticos y reconstruir el filtro en el módulo; línea interna#30 cambia a número de línea en listado.
- Aprueba divulgación progresiva: grupos de módulos cerrados inicialmente, detalle fuera del resumen.

Carga intrínseca: entender entidades, estados y relación línea/solicitud. Carga extrínseca: perder filtros, perseguir estado en móvil, inferir si alarma está activa. Aprendizaje útil: la agrupación estable del menú; reforzarlo con enlaces contextualizados.

## Viaje emocional

Entrada: orden y sobriedad dan confianza. Primer pico:40 pendientes y14 críticos llaman la atención, pero la tarjeta no responde con el siguiente paso. Valle: decidir dónde ir y volver a filtrar; en móvil la prioridad está a la vista y el estado queda cortado. Reaseguro: etiquetas abierta/cerrada y coincidencia exacta del código confirman llegada. Final del resumen: inventario repetido y una invitación a expediente, sin cierre claro sobre qué se pudo gestionar. El rediseño debe cerrar el circuito número→conjunto→registro y confirmar el contexto con un encabezado/filtro visible.

## Personas

- **Alex, operador experto:** desde40 pendientes no puede entrar al conjunto con un gesto. Gestionar abre todas; luego decide estado y vuelve a buscar. El acceso por código es una fortaleza. No atribuir requisitos de operación masiva al dashboard sin estudiar esa tarea.
- **Sam, teclado/lectura asistida:** estados textuales ayudan. La tabla móvil del dashboard usa un div desplazable sin tabindex/rol o pista, a diferencia del componente accesible documentado para otras tablas. No se hizo una prueba completa con lector de pantalla; comprobar foco real y navegación horizontal antes de darla por accesible.
- **Casey, móvil interrumpido:** encuentra el número40 pronto pero no la acción asociada; tras desplazarse ve prioritarias altas y tiene que deslizar para confirmar cerrada. Fichas que mantengan estado y próxima acción juntos reducirían la necesidad de mantener contexto.

No se creó persona específica inventada: no hay AGENTS.md en raíz ni datos de audiencia adicionales en DESIGN.md que justifiquen nombres o roles más concretos que operador.

## Observaciones menores

- Repetir Resumen general en breadcrumb y Resumen de operaciones en h1 no bloquea, pero puede unificarse.
- Los iconos de KPI usan el mismo color secundario sobre cuatro pasteles distintos; aportan menos significado que su espacio sugiere.
- El área en blanco debajo del botón de Seguimiento es consecuencia del estiramiento del grid, no ausencia de datos observada.
- El total de clientes/líneas/inventario no equivale a activos, cobertura ni equipos funcionando. Conservar términos registrados/inventario.

## Propuesta concreta compatible con los datos

1. **Cabecera:** Resumen general, breve referencia al alcance registrado, Última consulta y Actualizar. Hora de consulta generada tras respuesta exitosa, sin fingir tiempo real.
2. **Franja principal Atención:**40 pendientes como dato dominante, definición Abiertas o en proceso y botón Ver pendientes; al lado o debajo, reparto textual de60 solicitudes:40 pendientes/20 cerradas. Unificar aquí lo repetido hoy entre tarjeta y Seguimiento.
3. **Contenido central:** Solicitudes recientes, conservando orden por fecha de apertura; cinco filas con código, fecha, línea, prioridad, estado y Ver ficha. En móvil cinco fichas compactas. No ordenar por urgencia ni inferir cola sin ampliar consulta.
4. **Contexto secundario:** bloque Eventos críticos históricos14 con enlace filtrado; bloque Base registrada:60 clientes,60 líneas; bloque Inventario:60 estaciones/60 antenas/60 equipos enlazados. Jerarquía inferior a pendientes, sin alarmismo en histórico.
5. **Acceso utilitario:** Consultar expediente de línea como acción secundaria de cabecera o bloque compacto cercano a actividad; no tarjeta promocional grande. Mantener sidebar y sistema visual actual.

En escritorio1163, asignar mayor ancho a actividad y una columna secundaria compacta, sin obligar a que cada panel comparta altura. En móvil: cabecera→pendientes+acción→reparto→recientes→histórico→base/inventario→expediente. La acción principal debe quedar en primera ventana y el estado de cada registro no debe requerir desplazamiento lateral.

**Preguntas para la síntesis:** ¿La entrada más frecuente es atender solicitudes o consultar un expediente? ¿Qué decisión debe poder tomarse con14 eventos históricos, si no representan alarmas activas? ¿Qué datos del resumen puede comprimirse sin perjudicar el trabajo de consulta?

## Límites y limpieza

Capturas inspeccionadas con view_image: usuario-viewport, desktop-full, mobile-full, mobile-viewport, solicitudes-destino y eventos-destino. evidencia JSON conserva métricas/recorridos. `mobile-attention.png` es una captura posterior a expandir Monitoreo en escritorio y redimensionar; la automatización desplazó también horizontalmente al enfocar el panel. Se descarta para conclusiones: no afirmar un fallo reproducido de sidebar a partir de ella. Las capturas móviles iniciales y sus medidas son las utilizadas.

No auditoría completa de teclado, lector de pantalla, conexiones lentas, fallos ni grandes volúmenes. No proponer falsas métricas en vivo, tendencias, SLA ni severidad resuelta. Solo lectura de datos de negocio. Cuenta sintética operator noadmin y sus sesiones eliminadas mediante username exacto en finally; navegador cerrado. Helpers en tmp/dashboard_critique_a.py y .cjs no contienen credenciales; se pueden conservar como procedimiento reproducible. Primer intento local bloqueó sockets y no pudo crear cuenta; segundo intento autorizado terminó y limpió correctamente.
