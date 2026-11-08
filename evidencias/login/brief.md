# Login de Telecom

Solicitud: «Impeccable, rediseña el login». Superficie operativa acotada dentro de la identidad existente; no se cambia la marca, la autenticación, las cuentas ni las pantallas internas. Implementación directa en código, sin nueva identidad o comp de imagen.

## OWN-WORLD

Modo Operate. Un operador o lector ingresa desde su escritorio o teléfono para trabajar con los datos del proyecto. Se heredan Segoe UI, el azul `#102a3d` del sidebar, texto claro `#e6eef4`, secundario oscuro `#afc4d3` y la acción verde `--ui-action`. Formulario sobre blanco para lectura y autocompletado; contexto azul oscuro en escritorio. Sin imágenes, fuentes remotas, halos ni círculos decorativos.

## FORM

Formulario primero en lectura y teclado. Marca y nombre del producto arriba; campos y acción en una columna de hasta 400 px. Contexto de las tres áreas del proyecto a la derecha en escritorio, oculto hasta 800 px para priorizar el acceso. Ayuda con el administrador y pie académico. Composición local dentro del sistema existente, sin ronda de identidad o seed.

## FIRST VIEWPORT

Título «Inicia sesión», descripción breve, usuario, contraseña con visibilidad reversible y «Entrar al panel». Deben verse a 1266×884 y 390×844; se permite desplazamiento vertical en teléfonos pequeños o ante errores extensos. No hay publicidad ni pruebas sociales inventadas.

## INTERACTION

Autocompletado nativo; validación de campos obligatorios; Enter envía. Mostrar contraseña conserva el texto y comunica `aria-pressed`. La petición muestra «Ingresando…», declara `aria-busy` y bloquea envíos duplicados. Errores en `role=alert`, con foco y datos conservados. Un fallo de conexión muestra la recuperación que ya ofrece la API. Se mantiene el servicio de autenticación y su sesión.

## MOTION

Sin secuencia de entrada. El único movimiento informativo es el indicador de la petición pendiente, con la regla existente de movimiento reducido. Foco visible, campos de 52 px y botón de visibilidad de 44 px. Verificar las capturas y los estados sin depender de animaciones.

## Evidencia

`resultado.json`: siete comprobaciones de navegador aprobadas, sin errores JavaScript; anchos de 320, 390, 768, 1024, 1266 y 1440 px. Las capturas desktop, user-1266 y mobile se duplican en `.impeccable/review/`. `loading.png`, `error.png` y `mobile-error.png` registran los estados adicionales con datos sintéticos. La cuenta del ingreso real se eliminó al terminar. Compilación de producción aprobada.

DESIGN.md ya describe el sistema vigente y permanece intacto en este trabajo. PRODUCT.md no existía antes; el contexto de Impeccable de esta sesión permitió actuar sobre una superficie acotada usando la implementación existente.
