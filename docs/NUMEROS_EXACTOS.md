# Decimales exactos en MongoDB y en la interfaz

H14 corrige la lectura, el cálculo de versiones, la edición, la auditoría y los reportes de valores BSON Decimal128. No convierte toda la muestra existente: las nuevas entradas y las ediciones de campos MongoDB decimales usan Decimal128; los campos enteros y los importes de Oracle conservan sus reglas.

## Entrada y almacenamiento

Los controles decimales conservan el texto introducido y admiten notación científica. El servidor valida la representación sin pasar por `float`. El constructor Decimal128 rechaza valores que necesiten redondeo para almacenarse, así como exponentes fuera de su rango. Se rechazan nuevas entradas no finitas. La cantidad de SMS debe ser un entero no negativo representable en BSON de 64 bits.

Para integraciones que requieran precisión, enviar el número como cadena JSON, por ejemplo `"0.1234567890123456789012345678901234"`. Enviar un número que el cliente ya convirtió a punto flotante puede haberlo redondeado antes de llegar a la API.

Estas reglas siguen el contrato del controlador: Decimal128 admite 34 cifras significativas y su constructor comprueba pérdida de precisión y desbordamiento. [Documentación oficial de PyMongo](https://pymongo.readthedocs.io/en/stable/api/bson/decimal128.html).

## Lectura, edición y auditoría

- Los valores Decimal128 de campos numéricos viajan como texto decimal exacto. Los enteros que exceden el rango exacto de JavaScript también viajan como texto.
- Los campos JSON técnicos editables, como contexto o detalle, conservan decimales e enteros grandes mediante los marcadores estándar `$numberDecimal` y `$numberLong`. El servidor los reconstruye como números BSON al guardar; no los convierte inadvertidamente en cadenas o en objetos del negocio.
- Las versiones distinguen Decimal128 de cadenas, `Decimal` de Python y números binarios. Para Decimal128 se utiliza su representación binaria BSON, conservando también diferencias de escala y valores especiales importados.
- La auditoría conserva los dígitos completos. No se convierte un decimal exacto a `float` para preparar JSON.
- Un Decimal128 especial importado, como NaN en una métrica, puede consultarse y corregirse. No se acepta como nueva entrada numérica. Un reporte con totales no finitos devuelve un error controlado que pide revisar o acotar los registros.

## Totales y exportaciones

Los consumos se agrupan en MongoDB con aritmética decimal, convirtiendo los valores numéricos admitidos a Decimal128. Esa agregación tiene la precisión y el rango propios de Decimal128. Los totales de grupos calculados en Python utilizan un contexto suficiente para sumar sus cifras, superior al contexto decimal predeterminado cuando hace falta.

Los valores `double` existentes conservan su naturaleza aproximada; convertirlos no reconstruye dígitos que ya se hubieran perdido antes. Para cantidades que requieran precisión decimal se usa la entrada textual y Decimal128.

La interfaz presenta los totales exactos sin convertirlos a `Number`. Las cantidades de CSV y PDF conservan su representación decimal; los importes monetarios siguen su presentación intencional de dos decimales.

Se comprobaron lectura y edición de 34 cifras, conservación dentro de JSON anidado, auditoría, diferencias de versión por tipo, límites de entrada, enteros SMS mayores que el rango exacto de JavaScript, expediente y descargas CSV/PDF. El recorrido de navegador edita una cantidad de 34 cifras y comprueba su valor y su presentación en el reporte.
