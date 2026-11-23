import { localDate, nested, type Entity, type Json, type Row } from './api.ts';
import { formatError } from './form-rules.ts';
import { jsonErrors } from './nested-rules.ts';
import { decimalText } from './numbers.ts';

export type FormValues = Record<string, Json>;

export const SERVICE_UNITS: Record<string, string> = { DATOS: 'MB', VOZ: 'MIN', SMS: 'SMS' };

export const SERVICE_ORIGINS: Record<string, string> = {
  DATOS: 'CORE_4G',
  VOZ: 'CENTRAL_VOZ',
  SMS: 'PLATAFORMA_SMSC',
};

export function parseStamp(value: Json): number | null {
  if (typeof value !== 'string' || !value.trim()) return null;
  const normalized = localDate(value);
  if (!normalized) return null;
  const ms = Date.parse(normalized);
  return Number.isNaN(ms) ? null : ms;
}

export function initial(entity: Entity, row?: Row, omit: string[] = []): FormValues {
  const values: FormValues = {};
  for (const [path, field] of Object.entries(entity.fields)) {
    if (field.readonly || omit.includes(path)) continue;
    const stored = row ? nested(row, path) : undefined;
    if (stored !== undefined && stored !== null) {
      // El control muestra hora de Lima. Se conserva el instante original hasta editarlo.
      values[path] = field.kind === 'date' ? String(stored).slice(0, 10) : stored;
      continue;
    }
    if (!row && field.enum?.length) {
      values[path] = field.enum[0];
      continue;
    }
    if (field.kind === 'json' && (!row || field.required))
      values[path] = field.spec?.bsonType === 'array' ? [] : {};
    else if (!row && path === 'periodo' && field.format === 'periodo_ym')
      values[path] = localDate().slice(0, 7);
    else if (!row && path === 'origen' && entity.fields.servicio)
      values[path] = SERVICE_ORIGINS[String(values.servicio ?? 'DATOS')] ?? 'CORE_4G';
    else if (!row && field.required && ['timestamp', 'date'].includes(field.kind))
      values[path] = field.kind === 'date' ? localDate().slice(0, 10) : localDate();
    else values[path] = '';
  }
  return values;
}

export function validate(entity: Entity, values: FormValues, omit: string[] = [], entityName = '') {
  const errors: Record<string, string> = {};
  for (const [path, field] of Object.entries(entity.fields)) {
    if (field.readonly || omit.includes(path)) continue;
    const value = values[path];
    if (value === '' || value == null || (typeof value === 'string' && !value.trim())) {
      if (field.required) errors[path] = 'Este campo es obligatorio.';
      continue;
    }
    if (
      field.kind === 'number' &&
      (!decimalText(value) || (field.integer && !Number.isSafeInteger(Number(value))))
    )
      errors[path] = 'Escribe un número válido.';
    if (field.maxLength && String(value).length > field.maxLength)
      errors[path] = `Máximo ${field.maxLength} caracteres.`;
    const format = formatError(field, value, values);
    if (format) errors[path] = format;
    if (field.kind === 'json' && field.spec) jsonErrors(value, field.spec, path, errors);
    if (['timestamp', 'date'].includes(field.kind))
      jsonErrors(value, { bsonType: 'date' }, path, errors);
    if (field.kind === 'number' && field.spec && !errors[path]) {
      const number = Number(value);
      const { minimum, maximum, exclusiveMinimum, exclusiveMaximum, maxAbs } = field.spec;
      const outOfRange =
        (minimum !== undefined && number < minimum) ||
        (exclusiveMinimum !== undefined && number <= exclusiveMinimum) ||
        (maximum !== undefined && number > maximum) ||
        (exclusiveMaximum !== undefined && number >= exclusiveMaximum) ||
        (maxAbs !== undefined && Math.abs(number) > Number(maxAbs));
      if (outOfRange) {
        if (entity.storage === 'Oracle' && minimum !== undefined && maximum !== undefined)
          errors[path] = `Debe estar entre ${minimum} y ${maximum}.`;
        else if (
          entity.storage === 'Oracle' &&
          minimum !== undefined &&
          exclusiveMaximum !== undefined
        )
          errors[path] = `Debe ser mayor o igual a ${minimum} y menor que ${exclusiveMaximum}.`;
        else if (
          entity.storage === 'Oracle' &&
          exclusiveMinimum !== undefined &&
          maximum !== undefined
        )
          errors[path] = `Debe ser mayor que ${exclusiveMinimum} y menor o igual a ${maximum}.`;
        else errors[path] = 'El valor está fuera del rango permitido.';
      }
      if (
        !errors[path] &&
        entityName === 'consumos_servicio' &&
        path === 'cantidad' &&
        String(values.servicio ?? '') === 'SMS' &&
        (!Number.isInteger(number) || number < 0)
      ) {
        errors[path] = 'Para SMS, la cantidad debe ser un número entero mayor o igual a 0.';
      }
    }
  }
  for (const [path, field] of Object.entries(entity.fields)) {
    const group = field.required_with_group;
    if (!group) continue;
    if (
      Object.keys(entity.fields).some(
        (key) => key.startsWith(group + '.') && values[key] !== '' && values[key] != null,
      ) &&
      (values[path] === '' || values[path] == null)
    )
      errors[path] = 'Completa este campo del grupo o deja todo el grupo vacío.';
  }
  if (entityName === 'CONTRATO' && !errors.fecha_fin) {
    const start = String(values.fecha_inicio ?? '').slice(0, 10);
    const end = String(values.fecha_fin ?? '').slice(0, 10);
    if (start && end && end < start)
      errors.fecha_fin = 'La fecha de fin no puede ser anterior al inicio.';
  } else if (entityName === 'SOLICITUD_ATENCION' && !errors.fecha_cierre) {
    const status = String(values.estado ?? '');
    const closeRaw = String(values.fecha_cierre ?? '').trim();
    if (status === 'CERRADA') {
      if (!closeRaw)
        errors.fecha_cierre = 'Indica la fecha de cierre cuando la solicitud está cerrada.';
      else {
        const opened = parseStamp(values.fecha_apertura);
        const closed = parseStamp(values.fecha_cierre);
        if (opened !== null && closed !== null && closed < opened)
          errors.fecha_cierre = 'La fecha de cierre no puede ser anterior a la apertura.';
      }
    } else if ((status === 'ABIERTA' || status === 'EN_PROCESO') && closeRaw) {
      errors.fecha_cierre = 'Deja vacía la fecha de cierre mientras la solicitud no esté cerrada.';
    }
  } else if (entityName === 'consumos_servicio' && !errors.unidad) {
    const svc = String(values.servicio ?? '');
    const expected = SERVICE_UNITS[svc];
    const unit = String(values.unidad ?? '');
    if (expected && unit && unit !== expected)
      errors.unidad = `Para ${svc}, la unidad debe ser ${expected}.`;
  } else if (entityName === 'registros_conexion') {
    if (!errors.fin) {
      const start = parseStamp(values.inicio);
      const end = parseStamp(values.fin);
      if (start !== null && end !== null && end < start)
        errors.fin = 'La hora de fin no puede ser anterior al inicio.';
    }
    const res = String(values.resultado ?? '');
    if (
      !errors.motivo &&
      (res === 'FALLIDA' || res === 'INTERRUMPIDA') &&
      !String(values.motivo ?? '').trim()
    )
      errors.motivo = 'Indica el motivo cuando la conexión no fue exitosa.';
  } else if (entityName === 'eventos_red' && !errors.id_antena) {
    if (String(values.tipo ?? '') === 'FALLO_ANTENA' && !String(values.id_antena ?? '').trim())
      errors.id_antena = 'Selecciona la antena afectada para un fallo de antena.';
  }
  return errors;
}
