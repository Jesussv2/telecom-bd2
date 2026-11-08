# Rediseño del login de Telecom

Composición centrada en la tarea de ingresar: formulario primero, contexto del proyecto a la derecha en escritorio y acceso simplificado en móvil. Se conserva el servicio de autenticación, las cuentas y las sesiones existentes.

## Verificación

- Compilación de producción aprobada.
- Siete comprobaciones de Chrome aprobadas, sin errores JavaScript; registro en `resultado.json`.
- Anchos comprobados: 320, 390, 768, 1024, 1266 y 1440 px, sin desbordamiento horizontal.
- Se verifican campos obligatorios, visibilidad reversible de contraseña, estado pendiente, bloqueo de controles y envíos duplicados, credenciales incorrectas, fallo de conexión y recuperación.
- El ingreso real con Enter abre el resumen; la cuenta temporal se elimina al terminar. Las simulaciones de error y las capturas usan datos de prueba.
- Contraste calculado en Chrome: texto mínimo 5,04:1; placeholder 6,04:1; borde de campo 3,27:1. Medición en `contraste.json`.
- La revisión mecánica de Impeccable no produjo hallazgos. La revisión visual pidió reforzar el borde de los campos; se corrigió a `#7b91a2`, se recompiló y se renovaron capturas y pruebas.
- Veredicto independiente de la corrección: `disposition: ship`, con el hallazgo de contraste resuelto y sin regresiones visibles por ese cambio. Esta aprobación se limita al ajuste revisado.

## Capturas

`desktop.png`, `user-1266.png` y `mobile.png` registran el estado inicial. `loading.png`, `error.png` y `mobile-error.png` muestran los estados adicionales. Las capturas iniciales de las tres dimensiones requeridas también están en `.impeccable/review/` para revisión independiente.

`brief.md` documenta el alcance y la composición. DESIGN.md y los tokens compartidos se conservan. Las pruebas emuladas no sustituyen un teléfono físico o una auditoría completa con lector de pantalla.

Implementación en `web/src/Login.tsx` y `web/src/login.css`; prueba repetible en `tests_web/browser_login.cjs` mediante credenciales de entorno `BD2_TEST_LOGIN`.
