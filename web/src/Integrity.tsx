import TableScroll from './TableScroll';
import { useEffect, useState, type FormEvent } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import { api, send, human, type Session } from './api';
type Finding = {
  collection: string;
  key: string;
  path: string;
  target_table: string;
  value: number;
  kind: string;
  version: string;
};
type Run = {
  id: string;
  started: string;
  status: string;
  documents: number;
  references: number;
  issue_count: number;
  findings: Finding[];
  duration_ms: number;
  error?: string;
  limit: number;
};
export default function Integrity({ user }: { user: Session }) {
  const [runs, setRuns] = useState<Run[]>([]),
    [interval, setIntervalSeconds] = useState<number>(),
    [error, setError] = useState(''),
    [repairError, setRepairError] = useState(''),
    [busy, setBusy] = useState(false),
    [selected, setSelected] = useState<Finding>(),
    [changes, setChanges] = useState<Record<string, number>>({}),
    [reason, setReason] = useState(''),
    [notice, setNotice] = useState('');
  async function load() {
    try {
      const result = await api<{ runs: Run[]; interval_seconds: number }>('/integrity');
      setRuns(result.runs);
      setIntervalSeconds(result.interval_seconds);
      setError('');
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  useEffect(() => {
    if (selected) return;
    const id = setInterval(() => {
      if (document.visibilityState === 'visible') void load();
    }, 30000);
    return () => clearInterval(id);
  }, [selected]);
  async function run() {
    setBusy(true);
    setError('');
    try {
      await api('/integrity/run', { method: 'POST' });
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const latest = runs[0];
  const related =
    latest?.findings.filter(
      (f) => f.key === selected?.key && f.collection === selected?.collection,
    ) ?? [];
  async function repair(e: FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setBusy(true);
    setRepairError('');
    try {
      await api('/integrity/repair', {
        method: 'POST',
        headers: { 'If-Match': selected.version },
        body: send({
          collection: selected.collection,
          key: selected.key,
          replacements: changes,
          reason,
        }),
      });
      setSelected(undefined);
      setRepairError('');
      setNotice('Corrección guardada y auditada. Se ejecutará una nueva comprobación.');
      await api('/integrity/run', { method: 'POST' });
      await load();
    } catch (e) {
      setRepairError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">CONTROL DE DATOS</span>
          <h1>Consistencia entre motores</h1>
          <p>
            {interval === undefined
              ? 'Consultando la programación de revisiones…'
              : interval === 0
                ? 'Las revisiones automáticas están desactivadas. Puedes revisar manualmente.'
                : `Revisión automática cada ${Math.round(interval / 60)} minutos mientras el servidor está activo.`}
          </p>
        </div>
        <div className="row-actions">
          <Button variant="outline" onClick={() => void load()}>
            Actualizar
          </Button>
          {user.admin && (
            <Button disabled={busy} onClick={run}>
              {busy ? 'Revisando…' : 'Revisar ahora'}
            </Button>
          )}
        </div>
      </div>
      {notice && (
        <p className="success-note" role="status">
          {notice}
        </p>
      )}
      {error && !selected && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}
      <section className="panel operation-card">
        <h2>
          {!latest
            ? 'Sin revisiones todavía'
            : latest.status === 'CLEAN'
              ? 'Sin problemas detectados'
              : latest.status === 'ERROR' || latest.status === 'CANCELLED'
                ? 'Revisión incompleta'
                : `${latest.issue_count} referencias por revisar`}
        </h2>
        {latest && (
          <>
            <p>
              {new Date(latest.started).toLocaleString('es-PE', { timeZone: 'America/Lima' })} ·{' '}
              {latest.documents} documentos · {latest.references} referencias ·{' '}
              {Math.round(latest.duration_ms)} ms
            </p>
            {latest.error && <p role="alert">{latest.error}</p>}
          </>
        )}
        <p>
          La revisión compara lecturas sucesivas de Oracle y MongoDB. Confirma los hallazgos antes
          de corregirlos si hubo cambios simultáneos. No borra datos automáticamente.
        </p>
      </section>
      {!!latest?.findings.length && (
        <section className="panel">
          <TableScroll>
            <table className="records-table">
              <thead>
                <tr>
                  <th>Documento</th>
                  <th>Referencia</th>
                  <th>Problema</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {latest.findings.map((f, i) => (
                  <tr key={i}>
                    <td>
                      {human(f.collection)}
                      <br />
                      <small>{f.key}</small>
                    </td>
                    <td>
                      {f.path} = {f.value}
                      <br />
                      {human(f.target_table)}
                    </td>
                    <td>
                      {f.kind === 'ESTACION_DISTINTA'
                        ? 'Recurso de otra estación'
                        : 'Destino inexistente'}
                    </td>
                    <td>
                      {user.admin && user.role === 'operator' ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => {
                            setSelected(f);
                            setChanges({});
                            setReason('');
                            setError('');
                          }}
                        >
                          Corregir referencias
                        </Button>
                      ) : (
                        'Requiere administrador operador'
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
          {latest.issue_count > latest.findings.length && (
            <p>
              Se muestran los primeros {latest.limit} hallazgos. Corrígelos y vuelve a ejecutar la
              revisión.
            </p>
          )}
        </section>
      )}
      {runs.length > 1 && (
        <section className="panel operation-card">
          <h2>Revisiones anteriores</h2>
          {runs.slice(1, 10).map((r) => (
            <p key={r.id}>
              {new Date(r.started).toLocaleString('es-PE', { timeZone: 'America/Lima' })} ·{' '}
              {r.status === 'CLEAN'
                ? 'Sin problemas'
                : r.status === 'ERROR'
                  ? 'Incompleta'
                  : `${r.issue_count} hallazgos`}
            </p>
          ))}
        </section>
      )}
      <Dialog
        open={!!selected}
        onOpenChange={(v) => {
          if (!v && !busy) {
            setSelected(undefined);
            setRepairError('');
          }
        }}
      >
        <DialogContent>
          <DialogTitle>Reasignar referencias</DialogTitle>
          <DialogDescription>
            Comprueba el destino correcto en el módulo correspondiente. La corrección conserva el
            documento y registra los valores anteriores y nuevos.
          </DialogDescription>
          <form className="operation-form" onSubmit={repair}>
            {repairError && (
              <p className="error-banner" role="alert">
                {repairError}
              </p>
            )}
            {related.map((f) => (
              <label key={f.path}>
                {f.path} → {human(f.target_table)}
                <Input
                  type="number"
                  min={1}
                  step={1}
                  required
                  value={changes[f.path] ?? ''}
                  onChange={(e) => setChanges((v) => ({ ...v, [f.path]: Number(e.target.value) }))}
                />
              </label>
            ))}
            <label>
              Motivo de la corrección
              <Input
                required
                minLength={10}
                maxLength={300}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </label>
            <Button disabled={busy} type="submit">
              {busy ? 'Guardando…' : 'Aplicar corrección auditada'}
            </Button>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
