# Formularios, consultas y accesibilidad — fase 4

Correcciones del 8 de noviembre de 2026, sobre la interfaz web existente. Se conservan la navegación, los módulos y la muestra comercial; las pruebas escriben exclusivamente en copias efímeras.

## Seleccionar un registro relacionado

La búsqueda utiliza las coincidencias del servidor sin aplicar un segundo filtro incompatible en el navegador. Los contratos muestran código, cliente, documento, plan y línea; las líneas y recursos incluyen contexto comercial o de estación. Las etiquetas se resuelven por lotes.

El selector muestra hasta 50 coincidencias y avisa cuando hay más. Para continuar se acota el texto. La selección actual se conserva aunque no coincida con una búsqueda nueva. Se puede recorrer con flechas, seleccionar con Enter y cerrar con Escape. Un fallo ofrece reintento; un resultado vacío indica que no hubo coincidencias.

La API conserva `choices` por compatibilidad e incorpora `matches`, `selected_choice`, `more` y `limit`. La interfaz utiliza `matches` para las opciones y `selected_choice` para resolver el valor actual. Un registro seleccionado fuera de la búsqueda no se presenta como una coincidencia falsa.

## Consultar una ficha

Las fichas consultan el registro y sus referencias mediante `/api/entities/{módulo}/{id}/details`. Muestran nombres, documentos o códigos de negocio como datos principales y el ID como información secundaria. Los recursos de una incidencia se resuelven también por elemento. Los enlaces permiten abrir la ficha relacionada.

Este comportamiento funciona desde la tabla y desde un enlace directo, incluido otro enlace dentro del mismo módulo. El estado de carga y el fallo con reintento se presentan dentro de la ficha. Una referencia inexistente se identifica como no disponible y conserva su ID; no se inventa un nombre. Los datos de presentación no se agregan al documento editable ni a su versión de concurrencia.

## Completar intervenciones, evidencias y recursos

Cada intervención o evidencia es un grupo con campos etiquetados y controles propios. Los recursos se agregan individualmente y se eligen por su etiqueta. Las listas vacías siguen siendo válidas según el modelo; un elemento agregado debe estar completo.

El navegador y la API validan tipos, campos obligatorios, fechas, listas e identificadores. Los errores utilizan rutas como `acciones.0.autor`, `evidencias.0.ruta` o `recursos.id_antena.1`. Cada control tiene ID único, etiqueta y asociación con su ayuda/error. El foco pasa al campo correspondiente al intentar guardar. Los grupos opcionales de ubicación se completan juntos cuando se introduce alguna coordenada.

La validación conserva los metadatos documentales adicionales. Una respuesta 422 mantiene lo escrito; un conflicto 409 permite consultar la versión actual y comparar antes de decidir si se descarta el borrador. Los espacios de ayuda/error se reservan para evitar que aparezca un mensaje durante el clic y desplace los botones de agregar.

## Sesión vencida y descargas

Las consultas JSON y las descargas utilizan el mismo manejo de errores autenticados. Una respuesta 401 devuelve al acceso con una explicación; no ofrece reintentos de una descarga sin sesión ni produce un archivo falso. Después de ingresar se debe volver a consultar el reporte antes de descargar.

Las respuestas CSV/PDF se comprueban antes de crear el archivo: una respuesta HTML o vacía muestra un error. La descarga en curso se cancela al cambiar de sección o de filtros. Los fallos de red conservan una salida de recuperación. Esto no implica que un formulario se guarde automáticamente al caducar la sesión.

## Eliminar un registro

La confirmación identifica el registro por su nombre o código e ID. Explica que el borrado es permanente, que las dependencias pueden impedirlo y que el historial de cambios se conserva aunque el registro se elimine. El listado utiliza el mismo criterio, sin prometer que tener auditoría impida borrar.

Se comprueban ambos casos: un cliente sin dependencias se elimina conservando sus eventos de creación/eliminación; un cliente con contratos asociados permanece y recibe el rechazo por dependencias.

## Alcance de accesibilidad comprobado

Los nombres accesibles del perfil y del inventario se obtienen del texto visible. Los desplegables exponen listas de opciones. Los modales aíslan el fondo con `inert`, contienen el foco y lo devuelven al control de origen al cerrar cuando ese control sigue disponible. Se corrigió el contraste del estado hover del botón principal mediante `--ui-action-hover`, conservando la paleta de Telecom.

La validación combina Chrome, teclado sintetizado, pantallas emuladas de 1440 y 390 px y axe-core 4.14.0, fijado como dependencia de desarrollo. Comprueba geometría de los diálogos, ausencia de desbordamiento de página, foco, etiquetas y asociaciones de errores. Las respuestas de fallo de red, 422 y 401 se inyectan en el navegador sobre el servidor aislado; los guardados válidos, la concurrencia, los permisos y las dependencias también se prueban contra los motores reales.

Se conservan los resultados `incomplete` de axe. Los referentes `aria-controls` se verifican contra IDs y roles reales del DOM; los contrastes señalados por solapamiento se revisan con los colores calculados y las capturas. Los dos guardianes internos de foco de Radix se identifican como tales y se contrasta el recorrido de teclado. Estos controles no convierten un resultado incompleto en una certificación.

**Pendiente explícito:** prueba auditiva con lector de pantalla, control por voz, alto contraste del sistema, dispositivo físico y zoom de navegador al 200 %. H13 mantiene pendiente la comprobación con lector requerida en el plan; las discrepancias confirmadas de nombres quedaron corregidas. No se presenta esta revisión como certificación WCAG ni como cobertura de todos los estados de la aplicación.

## Repetición y evidencia

`scripts/Validar-Proyecto.ps1` ejecuta las suites y ambos recorridos de navegador con las muestras de 30 y 60 registros por entidad. `-SoloNavegador -Muestra 30` permite iterar la interfaz conservando el aislamiento; ese resultado se marca `NAVEGADOR` y no equivale a ejecutar las suites. `-SinNavegador` y `-SoloNavegador` son excluyentes.

Cada ejecución conserva su resultado, las capturas, `formularios_accesibilidad.json`, las huellas antes/después y la eliminación de sus destinos. Los resultados finales de este bloque se consolidan en `evidencias/correcciones_formularios_consultas/`. Los intentos anteriores fallidos se conservan en sus carpetas originales.
