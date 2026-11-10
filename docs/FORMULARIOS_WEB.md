# Validaciones y formularios de la versión web

Esta mejora se aplica a la interfaz web y a su API. Se conserva intacta la aplicación de escritorio, sus accesos y su lógica original para poder compararlas. Ambas siguen utilizando las mismas bases de datos.

## Reglas de entrada

- **DNI:** exactamente ocho dígitos.
- **Carné de extranjería (CE):** exactamente nueve dígitos.
- **RUC:** exactamente once dígitos.
- **Documentos:** se conservan los ceros iniciales y se rechazan letras, espacios interiores y longitudes incorrectas. Se verifica el formato; no se consulta identidad, vigencia ni estado tributario en registros oficiales. La muestra de RUC no exige dígito verificador.
- **Celulares:** nueve dígitos, comenzando en 9. Se aceptan números nacionales, `+51`, `0051` o `51`, con espacios, guiones o paréntesis. El contacto del cliente se guarda como `+51` seguido del número; la línea se guarda en formato nacional de nueve dígitos.
- **Correo:** se exige una dirección completa con dominio y extensión. Se eliminan espacios exteriores y se guarda el dominio en minúsculas. No se comprueba la existencia del buzón. Correo y teléfono de contacto siguen siendo opcionales.
- **Duplicados:** la API identifica documentos repetidos del mismo tipo y números de línea ya registrados. En una edición admite los valores que pertenecen al mismo registro. Los índices únicos de Oracle siguen siendo la protección final ante escrituras simultáneas.
- **Campos generales:** la API comprueba campos obligatorios, longitudes, valores de lista y números antes de escribir. Se conservan las reglas de integridad y de negocio existentes.

Las reglas se ejecutan en el navegador para orientar al usuario y también en la API para proteger las escrituras directas. Los errores de entrada y los duplicados de documento/línea se devuelven con estado HTTP 422 y mensajes por campo. Otras restricciones de negocio o de la base conservan sus mensajes generales.

## Formularios

Los errores aparecen debajo del campo y se enfoca el primero que requiere atención. Se conservan los valores introducidos cuando falla el guardado. La ayuda del documento cambia al elegir DNI, CE o RUC; los contactos incluyen ejemplos de formato.

Las referencias a clientes, planes, estaciones, contratos y demás registros utilizan selectores con búsqueda en el servidor. Puedes escribir nombre, código, documento o número según el módulo. Se muestran hasta 50 coincidencias por búsqueda; afina el texto para localizar otro registro. El registro que ya estaba seleccionado se recupera también al editar.

Utiliza las flechas para recorrer resultados, Enter para seleccionar y Escape para cerrar el selector conservando el formulario. Las referencias opcionales incluyen «Sin especificar», seleccionable también con teclado. Los selectores muestran carga, resultados vacíos y una opción para reintentar si falla la conexión. Se ajustan al ancho de pantallas pequeñas.

Los listados muestran nombres o números legibles para las referencias. La búsqueda de contratos reconoce el nombre del cliente; la búsqueda de registros de conexión reconoce el número de línea. Los identificadores se conservan internamente para las relaciones y los registros existentes no se reescriben.

En el alta de contrato y línea, un error de la línea se señala en el segundo paso. El usuario puede corregirlo conservando las condiciones del contrato. La transacción de Oracle conserva la creación conjunta de ambos registros.

## Uso y pruebas

Actualiza la web con F5. Después del reinicio de la API necesitas iniciar sesión nuevamente; las credenciales son las mismas.

Las pruebas de integración y formatos se ejecutan con `scripts/Probar-Web.ps1`. La revisión general de Chrome se ejecuta con `scripts/Probar-Navegador-Web.ps1` y los casos nuevos de formularios con `scripts/Probar-Formularios-Web.ps1`. Los casos de escritura crean registros temporales y los eliminan al terminar.

Las capturas y el resultado específico de formularios están en `evidencias/formularios/`. `scripts/Verificar-Escritorio-Conservado.ps1` confirma que los 13 archivos protegidos de la versión original mantienen sus huellas SHA256.

## Referencias

- [SUNAT: RUC de once dígitos](https://centrovirtual.sunat.gob.pe/tramites/inscribete-ruc).
- [Ministerio de Transportes y Comunicaciones: numeración móvil nacional](https://portal.mtc.gob.pe/page_english/front-end/services/questions.html).
- [Ministerio de la Mujer: formatos DNI y CE](https://portalestadistico.warminan.gob.pe/wp-content/uploads/2026/02/Instructivo-Empoderamiento-Economico-2025-vf-F.pdf).
- [W3C: patrón de interacción de combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/).
- [Radix: Popover y gestión del foco](https://www.radix-ui.com/primitives/docs/components/popover).
