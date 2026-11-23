import type { Json, Field } from './api';

export function phoneDigits(value: string) {
  let compact = value.trim().replace(/[\s()\-]/g, '');
  if (compact.startsWith('+51')) compact = compact.slice(3);
  else if (compact.startsWith('0051')) compact = compact.slice(4);
  else if (compact.startsWith('51') && compact.length === 11) compact = compact.slice(2);
  return /^9[0-9]{8}$/.test(compact) ? compact : null;
}
function validIpv4(text: string) {
  const parts = text.split('.');
  return (
    parts.length === 4 && parts.every((p) => /^(0|[1-9][0-9]{0,2})$/.test(p) && Number(p) <= 255)
  );
}
function validIpv6(text: string) {
  if (!text.includes(':')) return false;
  let candidate = text;
  let embeddedV4 = false;
  if (candidate.includes('.')) {
    const lastColon = candidate.lastIndexOf(':');
    const tail = candidate.slice(lastColon + 1);
    if (!validIpv4(tail)) return false;
    candidate = candidate.slice(0, lastColon + 1) + '0:0';
    embeddedV4 = true;
  }
  if (/[^0-9a-fA-F:]/.test(candidate)) return false;
  const halves = candidate.split('::');
  if (halves.length > 2) return false;
  const groups = halves.flatMap((h) => (h === '' ? [] : h.split(':')));
  const validGroups = groups.every((g) => /^[0-9a-fA-F]{1,4}$/.test(g));
  const okLen = halves.length === 2 ? groups.length < 8 : groups.length === 8;
  return validGroups && okLen && (!embeddedV4 || groups.length >= 2);
}
export function formatError(field: Field, value: Json, values: Record<string, Json>) {
  const text = String(value ?? '').trim();
  if (!text) return '';
  if (field.format === 'documento_peru') {
    const kind = String(values.tipo_documento),
      size = field.document_lengths?.[kind];
    if (size && !new RegExp('^[0-9]{' + size + '}$').test(text))
      return `El ${kind} debe contener exactamente ${size} dígitos, sin espacios ni letras.`;
  }
  if (field.format === 'telefono_peru' && !phoneDigits(text))
    return 'Escribe un celular de 9 dígitos que comience en 9; puedes incluir +51.';
  if (field.format === 'email') {
    const parts = text.split('@'),
      local = parts[0],
      domain = parts[1] ?? '',
      segments = domain.split('.');
    if (
      parts.length !== 2 ||
      !local ||
      local.length > 64 ||
      !/^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$/.test(local) ||
      local.startsWith('.') ||
      local.endsWith('.') ||
      local.includes('..') ||
      segments.length < 2 ||
      segments.some((part) => !/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$/.test(part)) ||
      !/^[A-Za-z]{2,63}$/.test(segments.at(-1) ?? '')
    )
      return 'Escribe un correo como nombre@dominio.pe.';
  }
  if (field.format === 'periodo_ym' && !/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(text))
    return 'Usa el formato AAAA-MM, por ejemplo 2026-11.';
  if (field.format === 'iccid' && !/^[0-9]{19,20}$/.test(text.replace(/[\s\-]/g, '')))
    return 'El ICCID debe contener entre 19 y 20 dígitos.';
  if (field.format === 'ip' && !validIpv4(text) && !validIpv6(text))
    return 'Escribe una dirección IP válida (ej. 192.0.2.15).';
  return '';
}
export function hint(field: Field, values: Record<string, Json>) {
  if (field.format === 'documento_peru') {
    const kind = String(values.tipo_documento),
      size = field.document_lengths?.[kind];
    return size ? `${kind}: ${size} dígitos, sin espacios ni letras.` : '';
  }
  return field.hint ?? (field.kind === 'timestamp' ? 'Hora local de Lima' : '');
}
