export type Json = string | number | boolean | null | Json[] | { [key: string]: Json };
export type Row = Record<string, Json>;
export type BsonSpec = {
  bsonType: string | string[];
  items?: BsonSpec;
  properties?: Record<string, BsonSpec>;
  required?: string[];
  enum?: Json[];
  minLength?: number;
  maxLength?: number;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  exclusiveMaximum?: number;
  scale?: number;
  maxAbs?: string;
};
export type Field = {
  kind: string;
  integer?: boolean;
  required: boolean;
  readonly?: boolean;
  immutable?: boolean;
  required_with_group?: string;
  enum?: (string | number)[];
  ref?: [string, string] | null;
  item_ref?: [string, string];
  maxLength?: number;
  label: string;
  format?: string;
  hint?: string;
  placeholder?: string;
  inputMode?: 'numeric' | 'tel' | 'email';
  sortable?: boolean;
  document_lengths?: Record<string, number>;
  spec?: BsonSpec;
};
export type Entity = {
  label: string;
  singular: string;
  create_label: string;
  fields: Record<string, Field>;
  columns: string[];
  sections: [string, string[]][];
  primary: string;
  filter: string | null;
  storage: string;
  geography_filter?: boolean;
};
export type Meta = { groups: Record<string, string[]>; entities: Record<string, Entity> };
export type Session = {
  username: string;
  display: string;
  role: 'operator' | 'reader';
  csrf: string;
  admin: boolean;
  must_change: boolean;
};
export type Page = {
  rows: Row[];
  references?: Record<string, Record<string, string>>;
  total: number;
  page: number;
  page_size: number;
};
export type Dashboard = {
  counts: Record<string, number>;
  pending: number;
  critical: number;
  recent: Row[];
};
let csrf = '';
let expiredNotified = false;
export function useToken(token: string) {
  csrf = token;
  if (token) expiredNotified = false;
}
export class ApiError extends Error {
  status: number;
  errors: Record<string, string>;
  scope?: string;
  constructor(
    status: number,
    message: string,
    errors: Record<string, string> = {},
    scope?: string,
  ) {
    super(message);
    this.status = status;
    this.errors = errors;
    this.scope = scope;
  }
}
async function request(path: string, options: RequestInit = {}): Promise<Response> {
  let response: Response;
  const headers = new Headers(options.headers);
  if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  if (options.method && options.method !== 'GET') headers.set('X-CSRF-Token', csrf);
  try {
    response = await fetch('/api' + path, { ...options, credentials: 'same-origin', headers });
  } catch (error) {
    if (error instanceof TypeError)
      throw new ApiError(
        0,
        'No se pudo conectar con el servidor local. Abre Abrir-Web.cmd en la carpeta del proyecto y vuelve a intentarlo.',
      );
    throw error;
  }
  if (!response.ok) {
    if (
      response.status === 401 &&
      !['/auth/login', '/auth/me', '/auth/logout'].includes(path) &&
      !expiredNotified
    ) {
      expiredNotified = true;
      window.dispatchEvent(new Event('telecom:expired'));
    }
    const body = await response
      .json()
      .catch(() => ({ detail: 'No se recibió una respuesta válida.' }));
    throw new ApiError(
      response.status,
      typeof body.detail === 'string' ? body.detail : 'Revisa los datos del formulario.',
      body.errors ?? {},
      body.scope,
    );
  }
  return response;
}
export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await request(path, options);
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(response.status, 'No se recibió una respuesta válida.');
  }
}
export async function apiFile(
  path: string,
  mime: string,
  options: RequestInit = {},
): Promise<Blob> {
  const response = await request(path, options);
  if (!response.headers.get('content-type')?.toLowerCase().startsWith(mime))
    throw new ApiError(
      0,
      'El servidor no devolvió el archivo solicitado. Vuelve a consultar el reporte.',
    );
  const blob = await response.blob();
  if (!blob.size)
    throw new ApiError(0, 'El archivo recibido está vacío. Vuelve a consultar el reporte.');
  return blob;
}
export const send = (values: unknown) => JSON.stringify(values);
export function nested(row: Row, path: string): Json | undefined {
  let value: Json | undefined = row;
  for (const key of path.split('.'))
    value = value && typeof value === 'object' && !Array.isArray(value) ? value[key] : undefined;
  return value;
}
export function human(value: unknown) {
  return String(value ?? '')
    .replaceAll('_', ' ')
    .toLocaleLowerCase('es')
    .replace(/^./, (c) => c.toUpperCase());
}
export function displayName(name: string) {
  return name.replace(/ \[DEMO\](?=\s|$)/g, '');
}
export function lima(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat('es-PE', {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: 'America/Lima',
      }).format(date);
}
export function localDate(value?: Json) {
  if (value === '' || value === null) return '';
  if (
    typeof value === 'string' &&
    /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?$/.test(value)
  )
    return value;
  const date = value ? new Date(String(value)) : new Date();
  if (Number.isNaN(date.getTime())) return '';
  const parts = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'America/Lima',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).format(date);
  const ms = date.getUTCMilliseconds();
  return parts.replace(' ', 'T') + (value && ms ? '.' + String(ms).padStart(3, '0') : '');
}
export function display(field: string, value: Json | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  if (['monto', 'cargo_mensual', 'precio_pactado'].includes(field))
    return new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' }).format(
      Number(value),
    );
  if ((field.startsWith('fecha') || ['inicio', 'fin'].includes(field)) && typeof value === 'string')
    return ['fecha_inicio', 'fecha_fin', 'fecha_instalacion'].includes(field)
      ? value.slice(0, 10)
      : lima(value);
  if (typeof value === 'object') return JSON.stringify(value);
  return [
    'estado',
    'severidad',
    'prioridad',
    'resultado',
    'tipo',
    'medio',
    'nivel',
    'categoria',
    'servicio',
  ].includes(field)
    ? human(value)
    : String(value);
}
