# Rediseño del sidebar

Verificación en Chrome con una cuenta temporal de operador administrador, eliminada al terminar. La prueba solo navega y consulta datos de negocio.

- `01-desktop.png`: barra expandida y resumen.
- `02-grupo-abierto.png`: acceso directo a Planes y selección de ruta.
- `03-compacto.png`: preferencia compacta conservada tras recargar.
- `04-movil.png`: grupo desplegado dentro del menú móvil; captura de página completa con panel fijo a la altura del dispositivo.
- `resultado.json`: nueve comprobaciones aprobadas, sin errores JavaScript.
- `contraste.json`: 23 muestras de texto, tamaño mínimo 12 px y contraste mínimo 8,20:1 en el estado expandido medido.
- `detector.json`: sin hallazgos mecánicos de Impeccable en Sidebar.tsx, sidebar.css y App.tsx.

Compilación de producción aprobada. Anchos comprobados: móvil 390 px y escritorio/tablet 768, 1024, 1280 y 1440 px. Se comprueban navegación, permisos de administración visibles, preferencia local, ausencia de desbordamiento global en escritorio/tablet, cierre móvil, Escape y devolución de foco. La emulación no sustituye pruebas en un teléfono físico o con lector de pantalla.

Prueba reutilizable: `tests_web/browser_sidebar.cjs`; recibe las credenciales temporales mediante `BD2_TEST_LOGIN`, sin guardarlas en el repositorio.
