import { human } from './api';

const GOOD = new Set([
  'ACTIVO',
  'ACTIVA',
  'OPERATIVA',
  'OPERATIVO',
  'REGISTRADO',
  'CERRADA',
  'EXITOSA',
  'RECUPERACION',
]);
const BAD = new Set([
  'CANCELADO',
  'BAJA',
  'ANULADO',
  'FALLA',
  'FALLO_ANTENA',
  'CRITICA',
  'ALTA',
  'ERROR',
  'FALLIDA',
  'INTERRUMPIDA',
]);

export default function StatusPill({ value }: { value: unknown }) {
  const raw = String(value ?? '');
  const tone = GOOD.has(raw) ? 'good' : BAD.has(raw) ? 'bad' : 'neutral';
  return (
    <span className={'status-pill ' + tone}>
      <i aria-hidden="true" />
      {human(raw) || 'Sin estado'}
    </span>
  );
}
