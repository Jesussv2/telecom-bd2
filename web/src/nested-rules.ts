import type { BsonSpec, Json } from './api';

export function jsonErrors(
  value: Json,
  spec: BsonSpec,
  path: string,
  errors: Record<string, string>,
  required = true,
) {
  if (typeof value === 'string' && (spec.bsonType === 'object' || spec.bsonType === 'array')) {
    try {
      value = JSON.parse(value);
    } catch {
      errors[path] = 'Revisa el formato JSON.';
      return;
    }
  }
  const kinds = Array.isArray(spec.bsonType) ? spec.bsonType : [spec.bsonType];
  if (value === null || value === '' || (typeof value === 'string' && !value.trim())) {
    if (required || spec.minLength) errors[path] = 'Este campo es obligatorio.';
    return;
  }
  if (kinds.includes('object')) {
    if (
      typeof value !== 'object' ||
      Array.isArray(value) ||
      (Object.keys(value).length === 1 &&
        ['$numberDecimal', '$numberLong', '$numberDouble'].some((key) => key in value))
    ) {
      errors[path] = 'Escribe un objeto JSON, entre llaves.';
      return;
    }
    for (const [key, child] of Object.entries(spec.properties ?? {}))
      if (key in value || spec.required?.includes(key))
        jsonErrors(
          value[key] ?? null,
          child,
          path + '.' + key,
          errors,
          spec.required?.includes(key),
        );
  } else if (kinds.includes('array')) {
    if (!Array.isArray(value)) {
      errors[path] = 'Escribe una lista de elementos.';
      return;
    }
    if (spec.items)
      value.forEach((item, index) => jsonErrors(item, spec.items!, path + '.' + index, errors));
  } else if (kinds.includes('date')) {
    const text = String(value),
      date = new Date(text),
      day = text.slice(0, 10),
      calendar = new Date(day + 'T12:00:00Z');
    if (
      typeof value !== 'string' ||
      Number.isNaN(date.getTime()) ||
      Number.isNaN(calendar.getTime()) ||
      calendar.toISOString().slice(0, 10) !== day
    )
      errors[path] = 'Escribe una fecha y hora válidas.';
  } else if (kinds.includes('string')) {
    if (typeof value !== 'string') errors[path] = 'Escribe un texto válido.';
    else if (spec.maxLength && value.length > spec.maxLength)
      errors[path] = `Máximo ${spec.maxLength} caracteres.`;
  } else if (kinds.some((kind) => ['int', 'long', 'double', 'decimal'].includes(kind))) {
    const integer = !kinds.some((kind) => ['double', 'decimal'].includes(kind));
    let numeric: number | null = null;
    if (typeof value === 'number') {
      numeric = value;
    } else if (value && typeof value === 'object' && !Array.isArray(value)) {
      const entries = Object.entries(value);
      if (entries.length === 1) {
        const [tag, raw] = entries[0];
        if (
          (tag === '$numberDecimal' || tag === '$numberDouble' || tag === '$numberLong') &&
          typeof raw === 'string' &&
          raw.trim() !== '' &&
          Number.isFinite(Number(raw))
        ) {
          if (tag === '$numberLong' || !integer) numeric = Number(raw);
          else if (/^-?\d+$/.test(raw.trim())) numeric = Number(raw);
        }
      }
    }
    if (
      numeric === null ||
      !Number.isFinite(numeric) ||
      (integer && !Number.isSafeInteger(numeric))
    )
      errors[path] = 'Escribe un número válido del tipo indicado.';
    else if (
      (spec.minimum !== undefined && numeric < spec.minimum) ||
      (spec.maximum !== undefined && numeric > spec.maximum)
    )
      errors[path] = 'El valor está fuera del rango permitido.';
  }
  if (spec.enum && !spec.enum.includes(value)) errors[path] = 'Selecciona un valor de la lista.';
}

export function focusField(path: string) {
  let key = path;
  while (key) {
    const element = document.getElementById('field-' + key);
    if (element) {
      element.focus();
      return;
    }
    const dot = key.lastIndexOf('.');
    if (dot < 0) return;
    key = key.slice(0, dot);
  }
}
