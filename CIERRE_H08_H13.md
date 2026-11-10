# Cierre de H08 y H13

Actualización del 10 de noviembre de 2026, hora de Lima. Complementa la entrega académica del 9 de noviembre, que se conserva como edición histórica.

## H08. Uso de cuenta individual

Jesús completó personalmente el cambio inicial de `jesus.cordova` e ingresó de nuevo. La cuenta permanece activa, con rol de operador y administración de accesos. El agente no eligió, leyó ni solicitó su nueva contraseña.

Con autorización expresa del titular, se desactivaron `operador` y `consulta` desde Usuarios y accesos. Se verificó que ambas rechazan el ingreso HTTP con 401 y que sus sesiones están revocadas. Sus cuentas e historiales se conservan; una persona administradora puede reactivarlas deliberadamente si se requiere una demostración. Reiniciar la aplicación no debe restablecer su estado activo.

`lucia.demo` conserva su carácter ficticio, sin administración y con cambio inicial obligatorio; no representa al segundo integrante. Después de este cierre se confirmó a Fabrizio Castillo Jorge (202311375) y se creó `fabrizio.castillo`, operador sin administración y con primer cambio todavía pendiente. Sus evidencias y respaldo se registran aparte en `evidencias/incorporacion_fabrizio/`. Los usuarios técnicos de Oracle y MongoDB siguen separados de estas cuentas de la interfaz.

Las verificaciones públicas están en `evidencias/cierre_h08_h13/h08.json` y `accesos_http.json`. Los datos comerciales y sus permisos permanecieron iguales durante esa comprobación. La recuperación del nuevo estado de identidad se documenta mediante un certificado público; el respaldo cifrado y su clave DPAPI son privados y no se adjuntan al curso.

Se restauraron las siete tablas de identidad en un esquema aislado, se comprobaron acceso sintético y cuatro denegaciones de permisos, y se retiraron los destinos de prueba. El origen quedó intacto. Después del reinicio se confirmaron la administración personal, el estado desactivado de las compartidas y las cinco conexiones de disponibilidad. Los datos y metadatos comerciales de ambos motores coinciden con el corte académico del día 9: 540 filas y 360 documentos de negocio. Certificados: `respaldo_identidades.json` y `resultado.json` en la carpeta de evidencias del cierre.

## H13. Comprobación con Narrador

El titular activó el Narrador de Windows y confirmó que escuchaba los controles en Telecom. Se realizaron tres recorridos con la interfaz abierta en el navegador integrado:

1. Ficha de cliente: identificación del diálogo, nombre de María Fernanda, secciones Identificación, Contacto y Registro; recorrido de foco dentro del modal y regreso al control de apertura con Esc.
2. Formulario vacío: anuncio de Documento, ayuda de ocho dígitos, obligatoriedad y error; anuncio del error de Nombre al avanzar. Se comprobó `aria-invalid=true` y la asociación de ayuda/error mediante `aria-describedby`. Se canceló sin crear un cliente.
3. Expediente: búsqueda de la línea `980000001`, identificación de la persona y selección con flechas/Enter; avance con Tab hasta Consultar expediente.

La evidencia distingue la confirmación auditiva del titular de las observaciones del árbol de accesibilidad y el teclado realizadas por el agente. No se grabó audio ni se presenta una transcripción de la voz. El cierre complementa los análisis axe y recorridos de escritorio/móvil de la fase 4; no constituye certificación WCAG ni una comprobación de NVDA, JAWS o dispositivos físicos adicionales.

Resultados y alcance: `evidencias/cierre_h08_h13/h13.json`. Capturas: `cuentas.png`, `formulario_obligatorio.png` y `selector_linea.png`, en esa misma carpeta.

## Estado restante

H08 y H13 quedan cerrados dentro del alcance descrito. H15 continúa pendiente de instalación completa y recuperación en otro equipo. También faltan el traslado físico del respaldo y su clave a medios separados, los datos académicos aún desconocidos, el seguimiento real y la sustentación.

La edición del 9 de noviembre contiene los pendientes que existían ese día. Este cierre debe acompañarla para interpretar el estado actualizado; sus exportaciones y certificados no se sobrescriben.
