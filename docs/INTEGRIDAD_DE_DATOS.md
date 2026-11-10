# Correcciones de integridad: H01 y H02

Este bloque corrige la conservación de documentos MongoDB y las transiciones de contratos y líneas. Se apoya en la validación aislada incorporada en las fases 0 y 1. No necesita modificar el esquema ni los registros de demostración.

## Edición de documentos extensibles

La edición construye el documento a partir de la versión leída dentro de la transacción y aplica los campos declarados por el formulario. Conserva los campos adicionales que el formulario no administra, tanto en la raíz como dentro de objetos estructurados, por ejemplo `metricas.calibracion` o `recursos.origen`.

La misma composición se usa al reparar referencias. Los datos adicionales de importación, recursos y acciones ya no desaparecen por reconstruir el documento únicamente con los campos conocidos. La versión se comprueba antes de escribir y la auditoría registra el documento realmente almacenado.

El contrato de actualización es explícito:

- Los formularios envían su conjunto completo de campos conocidos. Omitir o vaciar un campo opcional declarado permite eliminarlo.
- Los grupos opcionales conservan sus propiedades adicionales aunque no tengan valores en campos conocidos, cuando el esquema permite ese resultado. Si se vacían los campos obligatorios de un grupo opcional como ubicación, se elimina el grupo completo para no almacenar un objeto inválido.
- Las listas se reemplazan por la lista enviada. No se unen elementos por posición ni se trasladan metadatos de un elemento eliminado a uno nuevo.
- Los objetos JSON libres, como `contexto` y `detalle`, se reemplazan por el valor enviado: el usuario puede quitar propiedades al editar ese objeto completo.
- Los campos adicionales ajenos al formulario no se editan ni se eliminan por enviar parámetros desconocidos al formulario.

MongoDB conserva escritura y auditoría dentro de la misma transacción de la web. Un fallo al guardar la auditoría revierte la edición. El servicio de escritorio reutiliza la composición de documentos y ahora opera sobre una copia independiente de comparación, solución aplicada a H06. La auditoría personal de la aplicación principal corresponde a la web.

## Reglas de contratos y líneas

Las validaciones compartidas por web y escritorio aplican estas reglas:

1. Un contrato activo debe tener una línea asociada. El alta conjunta permite crear ambos en una sola transacción.
2. Una línea solo puede estar activa cuando su contrato está activo.
3. No se puede suspender ni cancelar un contrato mientras tenga una línea activa. Primero hay que suspenderla o darla de baja.
4. No se puede eliminar ni reasignar la única línea de un contrato activo. Primero se cambia explícitamente el estado de la línea, si procede, y el del contrato.
5. Se permite reasignar una línea suspendida desde un contrato suspendido a otro compatible. La restricción de una línea por contrato sigue aplicada por Oracle.
6. Un alta conjunta incompatible revierte ambos registros y no deja una operación parcial.

La presencia de una línea y su estado activo son condiciones distintas: un contrato activo puede conservar una línea suspendida. Este bloque no introduce una cancelación automática ni una cascada oculta de cambios de estado.

Ejemplo de cancelación válida: suspender la línea y después cancelar el contrato. Ejemplo de reactivación de un contrato suspendido sin línea: registrar primero una línea suspendida, activar el contrato y después activar la línea. Un contrato nuevo activo utiliza el alta conjunta.

## Concurrencia y auditoría

Las operaciones comerciales adquieren los bloqueos Oracle en un orden común: contratos afectados por ID ascendente y, después, la línea existente. Una reasignación comprueba de nuevo el contrato de origen tras obtener los bloqueos; si otro escritor lo cambió, se devuelve un conflicto en la web.

Mientras una operación valida y confirma un estado, otra operación sobre la misma relación espera. Al continuar, valida el estado confirmado, no el que había antes de esperar. Esto protege las carreras de cancelación frente a activación, activación frente a borrado y dos reasignaciones de la misma línea.

Las precondiciones de versión de la web se mantienen. Las operaciones rechazadas por reglas de negocio no añaden auditoría de un cambio inexistente. Las reglas se aplican a los servicios de la aplicación; no equivalen a nuevas restricciones de estado para cualquier escritura administrativa directa en Oracle.

## Comprobación

Las regresiones de `tests_web/test_data_integrity.py` cubren conservación en web y escritorio, reparación de referencias, eliminación opcional, reemplazo de listas/JSON, rollback de auditoría, altas, cambios de estado, reasignación, borrado y concurrencia. La limpieza de las pruebas también respeta las transiciones y no desactiva las validaciones.

La verificación completa se ejecuta con:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1
```

El resultado de H01/H02 se registra en `evidencias/correcciones_integridad/resumen.json`. H14 y H06 se cerraron después, con su verificación en `evidencias/correcciones_decimal_escritorio/resumen.json`; sus detalles están en `NUMEROS_EXACTOS.md` y `COMPARACION_ESCRITORIO.md`.
