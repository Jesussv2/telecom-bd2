import { useEffect, useRef, useState } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { api } from './api';

type Status = {
  status: 'starting' | 'ready' | 'degraded';
  dependencies: Record<string, { ok: boolean }>;
  integrity: { status: string };
  monitor_stale?: boolean;
};
export default function Availability() {
  const [state, setState] = useState<Status>(),
    [failed, setFailed] = useState(false),
    [checking, setChecking] = useState(false);
  const current = useRef<AbortController | null>(null);
  async function check() {
    if (current.current) return;
    const controller = new AbortController();
    current.current = controller;
    setChecking(true);
    try {
      const result = await api<Status>('/status', { signal: controller.signal });
      setState(result);
      setFailed(false);
    } catch {
      if (!controller.signal.aborted) setFailed(true);
    } finally {
      if (current.current === controller) current.current = null;
      setChecking(false);
    }
  }
  useEffect(() => {
    void check();
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') void check();
    }, 20000);
    return () => {
      clearInterval(timer);
      current.current?.abort();
    };
  }, []);
  if (!failed && (!state || (state.status === 'ready' && state.integrity.status !== 'ERROR')))
    return null;
  const names = [
    ...new Set(
      Object.entries(state?.dependencies ?? {})
        .filter(([, value]) => !value.ok)
        .map(([key]) =>
          key.startsWith('oracle')
            ? 'Datos comerciales'
            : key.startsWith('mongo')
              ? 'Registros técnicos'
              : 'Accesos',
        ),
    ),
  ];
  const message = failed
    ? 'No pudimos comprobar la disponibilidad. Vuelve a consultar el estado.'
    : state?.status === 'starting'
      ? 'La aplicación está comprobando sus conexiones.'
      : names.length
        ? 'Conexión pendiente: ' +
          names.join(', ') +
          '. Algunas funciones pueden no responder hasta recuperar la conexión.'
        : state?.monitor_stale
          ? 'La comprobación de conexiones necesita actualizarse.'
          : 'La revisión de consistencia no terminó. Consulta su historial antes de corregir referencias.';
  return (
    <section className="availability-banner" role="status">
      <AlertCircle size={20} aria-hidden="true" />
      <p>{message}</p>
      <Button variant="outline" size="sm" disabled={checking} onClick={() => void check()}>
        <RefreshCw size={16} aria-hidden="true" />
        {checking ? 'Comprobando…' : 'Comprobar de nuevo'}
      </Button>
    </section>
  );
}
