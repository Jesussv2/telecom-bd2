import { useEffect, useId, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Database,
  Eye,
  LoaderCircle,
  Lock,
  Play,
  RefreshCw,
  ShieldCheck,
  Wrench,
  X,
  XCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import ReferenceSelect from './ReferenceSelect';
import { api, send, human, type Meta, type Session } from './api';

type Finding = {
  collection: string;
  key: string;
  path: string;
  target_table: string;
  value: number | string | null;
  kind: string;
  version: string;
};

type Run = {
  id: string;
  started: string;
  actor?: string;
  status: string;
  documents: number;
  references: number;
  issue_count: number;
  findings: Finding[];
  duration_ms: number;
  error?: string;
  limit: number;
};

const HISTORY_PREVIEW_COUNT = 9;

function formatNumber(value: number | undefined) {
  return new Intl.NumberFormat('es-PE').format(value ?? 0);
}

function formatDateTime(iso: string) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? iso
    : new Intl.DateTimeFormat('es-PE', {
        dateStyle: 'medium',
        timeStyle: 'medium',
        timeZone: 'America/Lima',
      }).format(date);
}

function formatTime(date: Date) {
  return new Intl.DateTimeFormat('es-PE', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    timeZone: 'America/Lima',
  }).format(date);
}

function formatDuration(ms: number | undefined) {
  if (ms === undefined || Number.isNaN(ms)) return '—';
  if (ms < 1) return '< 1 ms';
  if (ms < 1000) return `${formatNumber(Math.round(ms))} ms`;
  return `${(ms / 1000).toLocaleString('es-PE', { maximumFractionDigits: 2 })} s`;
}

function formatOrigin(actor?: string) {
  if (!actor || actor === 'programador') return 'Automática';
  return `Manual · ${actor}`;
}

function statusDescriptor(run?: Run) {
  if (!run) {
    return {
      tone: 'empty' as const,
      pillTone: 'neutral' as const,
      pillLabel: 'Pendiente',
      heading: 'Sin revisiones todavía',
    };
  }
  if (run.status === 'CLEAN') {
    return {
      tone: 'clean' as const,
      pillTone: 'good' as const,
      pillLabel: 'Íntegro',
      heading: 'Sin problemas detectados',
    };
  }
  if (run.status === 'CANCELLED') {
    return {
      tone: 'warning' as const,
      pillTone: 'neutral' as const,
      pillLabel: 'Cancelada',
      heading: 'Revisión cancelada',
    };
  }
  if (run.status === 'ERROR') {
    return {
      tone: 'warning' as const,
      pillTone: 'neutral' as const,
      pillLabel: 'Incompleta',
      heading: 'Revisión incompleta',
    };
  }
  return {
    tone: 'issues' as const,
    pillTone: 'bad' as const,
    pillLabel: 'Con hallazgos',
    heading:
      run.issue_count === 1
        ? '1 referencia por revisar'
        : `${formatNumber(run.issue_count)} referencias por revisar`,
  };
}

function historyPill(run: Run) {
  if (run.status === 'CLEAN') return { tone: 'good', label: 'Sin problemas' };
  if (run.status === 'CANCELLED') return { tone: 'neutral', label: 'Cancelada' };
  if (run.status === 'ERROR') return { tone: 'neutral', label: 'Incompleta' };
  return {
    tone: 'bad',
    label: run.issue_count === 1 ? '1 hallazgo' : `${formatNumber(run.issue_count)} hallazgos`,
  };
}

function findingProblem(kind: string) {
  if (kind === 'ESTACION_DISTINTA') {
    return { tone: 'neutral', label: 'Recurso de otra estación' };
  }
  return { tone: 'bad', label: 'Destino inexistente' };
}

export default function Integrity({
  user,
  meta,
  go,
}: {
  user: Session;
  meta?: Meta;
  go?: (path: string) => void;
}) {
  const [runs, setRuns] = useState<Run[]>([]),
    [interval, setIntervalSeconds] = useState<number>(),
    [loaded, setLoaded] = useState(false),
    [loading, setLoading] = useState(true),
    [running, setRunning] = useState(false),
    [saving, setSaving] = useState(false),
    [readAt, setReadAt] = useState<Date>(),
    [error, setError] = useState(''),
    [notice, setNotice] = useState(''),
    [showAllHistory, setShowAllHistory] = useState(false);

  const [selected, setSelected] = useState<Finding>(),
    [changes, setChanges] = useState<Record<string, string>>({}),
    [reason, setReason] = useState(''),
    [fieldErrors, setFieldErrors] = useState<Record<string, string>>({}),
    [repairError, setRepairError] = useState('');

  const activeFetch = useRef<AbortController | null>(null);
  const dialogPrefix = useId();
  const canRepair = user.admin && user.role === 'operator';

  function entityLabel(name: string, singular = false) {
    const entry = meta?.entities[name];
    if (entry) return singular ? entry.singular : entry.label;
    return human(name);
  }

  async function load(silent = false) {
    activeFetch.current?.abort();
    const controller = new AbortController();
    activeFetch.current = controller;
    if (!silent) {
      setLoading(true);
      setNotice('');
    }
    try {
      const result = await api<{ runs: Run[]; interval_seconds: number }>('/integrity', {
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      setRuns(result.runs);
      setIntervalSeconds(result.interval_seconds);
      setLoaded(true);
      setReadAt(new Date());
      setError('');
    } catch (e) {
      if (!controller.signal.aborted) {
        setError((e as Error).message || 'No se pudo consultar el estado de consistencia.');
      }
    } finally {
      if (activeFetch.current === controller) activeFetch.current = null;
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    return () => activeFetch.current?.abort();
  }, []);

  useEffect(() => {
    if (selected || running || saving) return;
    const id = setInterval(() => {
      if (document.visibilityState === 'visible') void load(true);
    }, 30000);
    return () => clearInterval(id);
  }, [selected, running, saving]);

  async function runCheck() {
    setRunning(true);
    setError('');
    setNotice('');
    try {
      const outcome = await api<Run>('/integrity/run', { method: 'POST' });
      await load(true);
      setNotice(
        outcome.status === 'CLEAN'
          ? 'Revisión completada sin problemas entre Oracle y MongoDB.'
          : outcome.status === 'ISSUES'
            ? `Revisión completada: se detectaron ${formatNumber(outcome.issue_count)} referencias por revisar.`
            : 'La revisión terminó de forma incompleta. Revisa el detalle registrado.',
      );
    } catch (e) {
      setError((e as Error).message || 'No se pudo ejecutar la revisión.');
    } finally {
      setRunning(false);
    }
  }

  const latest = runs[0];
  const previousRuns = useMemo(() => runs.slice(1), [runs]);
  const visibleHistory = showAllHistory
    ? previousRuns
    : previousRuns.slice(0, HISTORY_PREVIEW_COUNT);

  const related = useMemo(
    () =>
      latest?.findings.filter(
        (f) => f.key === selected?.key && f.collection === selected?.collection,
      ) ?? [],
    [latest, selected],
  );

  const findingsByDoc = useMemo(() => {
    const counts = new Map<string, number>();
    for (const f of latest?.findings ?? []) {
      const k = `${f.collection}::${f.key}`;
      counts.set(k, (counts.get(k) ?? 0) + 1);
    }
    return counts;
  }, [latest]);

  const affectedDocumentsCount = findingsByDoc.size;

  const historySummary = useMemo(() => {
    if (!previousRuns.length) return '';
    const withIssues = previousRuns.filter((r) => r.status === 'ISSUES').length;
    const incomplete = previousRuns.filter(
      (r) => r.status === 'ERROR' || r.status === 'CANCELLED',
    ).length;
    const totalLabel =
      previousRuns.length === 1
        ? '1 revisión previa'
        : `${formatNumber(previousRuns.length)} revisiones previas`;
    if (!withIssues && !incomplete) return `${totalLabel} · Todas sin problemas`;
    const parts = [totalLabel];
    if (withIssues)
      parts.push(
        withIssues === 1 ? '1 con hallazgos' : `${formatNumber(withIssues)} con hallazgos`,
      );
    if (incomplete)
      parts.push(incomplete === 1 ? '1 incompleta' : `${formatNumber(incomplete)} incompletas`);
    return parts.join(' · ');
  }, [previousRuns]);

  function openRepair(finding: Finding) {
    setSelected(finding);
    setChanges({});
    setReason('');
    setFieldErrors({});
    setRepairError('');
    setError('');
  }

  function closeRepair() {
    if (saving) return;
    setSelected(undefined);
    setFieldErrors({});
    setRepairError('');
  }

  function fieldControlId(path: string) {
    return `${dialogPrefix}-ref-${path.replace(/[^a-zA-Z0-9_-]/g, '-')}`;
  }

  const reasonId = `${dialogPrefix}-reason`;
  const reasonHintId = `${dialogPrefix}-reason-hint`;
  const reasonErrorId = `${dialogPrefix}-reason-error`;
  const trimmedReasonLength = reason.trim().length;

  function validateReason(value: string) {
    const len = value.trim().length;
    if (len < 10) return 'Escribe un motivo de al menos 10 caracteres.';
    if (len > 300) return 'El motivo no puede superar los 300 caracteres.';
    return '';
  }

  async function repair(e: FormEvent) {
    e.preventDefault();
    if (!selected) return;

    const nextErrors: Record<string, string> = {};
    const numericReplacements: Record<string, number> = {};
    let firstInvalidId = '';

    for (const f of related) {
      const raw = changes[f.path]?.trim() ?? '';
      const parsed = Number(raw);
      if (!raw || !Number.isInteger(parsed) || parsed <= 0) {
        nextErrors[f.path] =
          `Selecciona un registro válido de ${entityLabel(f.target_table, true).toLowerCase()}.`;
        if (!firstInvalidId) firstInvalidId = fieldControlId(f.path);
      } else {
        numericReplacements[f.path] = parsed;
      }
    }

    const reasonValidation = validateReason(reason);
    if (reasonValidation) {
      nextErrors.__reason = reasonValidation;
      if (!firstInvalidId) firstInvalidId = reasonId;
    }

    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      if (firstInvalidId) {
        document.getElementById(firstInvalidId)?.focus();
      }
      return;
    }

    setSaving(true);
    setRepairError('');
    setFieldErrors({});
    try {
      await api('/integrity/repair', {
        method: 'POST',
        headers: { 'If-Match': selected.version },
        body: send({
          collection: selected.collection,
          key: selected.key,
          replacements: numericReplacements,
          reason: reason.trim(),
        }),
      });
      setSelected(undefined);
      setRepairError('');
      setNotice('Corrección guardada y auditada. Se ejecutó una nueva comprobación.');
      await api('/integrity/run', { method: 'POST' });
      await load(true);
    } catch (e) {
      setRepairError((e as Error).message || 'No se pudo aplicar la corrección.');
    } finally {
      setSaving(false);
    }
  }

  const summary = statusDescriptor(latest);
  const scheduleText =
    interval === undefined
      ? 'Consultando programación…'
      : interval === 0
        ? 'Revisiones automáticas desactivadas'
        : `Revisión automática cada ${Math.round(interval / 60)} min`;

  return (
    <div className="integrity-view">
      <header className="integrity-heading">
        <div>
          <h1>Consistencia entre motores</h1>
          <p className="integrity-heading-lead">
            Verificación de referencias entre MongoDB y Oracle.
          </p>
          <div className="integrity-meta-line">
            <span className="integrity-meta-item">
              <Clock size={14} aria-hidden="true" />
              {scheduleText}
            </span>
            <span className="integrity-meta-item">
              {loading && !loaded ? (
                'Consultando revisiones…'
              ) : readAt ? (
                <>
                  Última consulta: <time dateTime={readAt.toISOString()}>{formatTime(readAt)}</time>{' '}
                  (Lima)
                </>
              ) : (
                'Pendiente de consulta'
              )}
            </span>
          </div>
        </div>
        <div className="integrity-heading-actions">
          <Button
            type="button"
            variant="outline"
            disabled={loading || running || saving}
            onClick={() => void load()}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} aria-hidden="true" />
            {loading && loaded ? 'Actualizando…' : 'Actualizar'}
          </Button>
          {user.admin && (
            <Button type="button" disabled={running || saving} onClick={() => void runCheck()}>
              {running ? (
                <LoaderCircle size={16} className="spin" aria-hidden="true" />
              ) : (
                <Play size={16} aria-hidden="true" />
              )}
              {running ? 'Revisando…' : 'Revisar ahora'}
            </Button>
          )}
        </div>
      </header>

      {notice && (
        <div className="integrity-notice" role="status">
          <CheckCircle2 size={19} aria-hidden="true" />
          <p>{notice}</p>
          <button
            type="button"
            className="integrity-notice-dismiss"
            aria-label="Cerrar aviso"
            onClick={() => setNotice('')}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      )}

      {error && !selected && (
        <div className="integrity-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" />
          <div>
            <strong>
              {loaded
                ? 'No se pudo actualizar la consistencia'
                : 'No se pudo cargar el estado de consistencia'}
            </strong>
            <p>{error}</p>
            {loaded && <p>Se conservan los datos de la última consulta correcta.</p>}
          </div>
          <Button
            type="button"
            variant="outline"
            disabled={loading || running}
            onClick={() => void load()}
          >
            Reintentar
          </Button>
        </div>
      )}

      <div aria-busy={loading || running}>
        {loading && !loaded ? (
          <div className="integrity-loading" aria-hidden="true">
            <div className="integrity-skeleton-panel">
              <div className="integrity-skeleton-bar is-title" />
              <div className="integrity-skeleton-bar is-subtitle" />
              <div className="integrity-skeleton-grid">
                <div className="integrity-skeleton-cell" />
                <div className="integrity-skeleton-cell" />
                <div className="integrity-skeleton-cell" />
                <div className="integrity-skeleton-cell" />
              </div>
            </div>
          </div>
        ) : (
          <>
            <section className="integrity-overview" aria-labelledby="integrity-status-title">
              <div className="integrity-status-header">
                <div className="integrity-status-main">
                  <div className={`integrity-status-mark is-${summary.tone}`} aria-hidden="true">
                    {summary.tone === 'clean' ? (
                      <CheckCircle2 size={22} />
                    ) : summary.tone === 'issues' ? (
                      <AlertTriangle size={22} />
                    ) : summary.tone === 'warning' ? (
                      <XCircle size={22} />
                    ) : (
                      <Database size={22} />
                    )}
                  </div>
                  <div className="integrity-status-copy">
                    <h2 id="integrity-status-title">{summary.heading}</h2>
                    <div className="integrity-status-sub">
                      {latest ? (
                        <>
                          <span className="integrity-status-sub-item">
                            <time dateTime={latest.started}>{formatDateTime(latest.started)}</time>
                            <span>(Lima)</span>
                          </span>
                          <span className="integrity-status-sub-item">
                            {formatOrigin(latest.actor)}
                          </span>
                        </>
                      ) : (
                        <span>Aún no se ha registrado ninguna comprobación en el servidor.</span>
                      )}
                    </div>
                  </div>
                </div>
                <span className={`status-pill ${summary.pillTone} integrity-status-badge`}>
                  <i aria-hidden="true" />
                  {summary.pillLabel}
                </span>
              </div>

              {latest?.error && (
                <div className="integrity-run-alert" role="alert">
                  <AlertTriangle size={17} aria-hidden="true" />
                  <p>{latest.error}</p>
                </div>
              )}

              {latest ? (
                <dl className="integrity-telemetry">
                  <div className="integrity-stat">
                    <dt>Documentos revisados</dt>
                    <dd>
                      <strong className="integrity-stat-value">
                        {formatNumber(latest.documents)}
                      </strong>
                      <span className="integrity-stat-hint">Colecciones en MongoDB</span>
                    </dd>
                  </div>
                  <div className="integrity-stat">
                    <dt>Referencias validadas</dt>
                    <dd>
                      <strong className="integrity-stat-value">
                        {formatNumber(latest.references)}
                      </strong>
                      <span className="integrity-stat-hint">Vínculos hacia Oracle</span>
                    </dd>
                  </div>
                  <div className="integrity-stat">
                    <dt>Hallazgos activos</dt>
                    <dd>
                      <strong
                        className={
                          'integrity-stat-value' +
                          (latest.issue_count > 0
                            ? ' is-issues'
                            : latest.status === 'CLEAN'
                              ? ' is-clean'
                              : '')
                        }
                      >
                        {latest.issue_count === 0 &&
                        (latest.status === 'ERROR' || latest.status === 'CANCELLED')
                          ? '—'
                          : formatNumber(latest.issue_count)}
                      </strong>
                      <span className="integrity-stat-hint">
                        {latest.issue_count > 0
                          ? latest.status === 'ERROR' || latest.status === 'CANCELLED'
                            ? 'Detectados antes de interrumpirse'
                            : affectedDocumentsCount === 1
                              ? 'En 1 documento afectado'
                              : `En ${formatNumber(affectedDocumentsCount)} documentos afectados`
                          : latest.status === 'CLEAN'
                            ? 'Sin discrepancias'
                            : 'Lectura sin concluir'}
                      </span>
                    </dd>
                  </div>
                  <div className="integrity-stat">
                    <dt>Duración</dt>
                    <dd>
                      <strong className="integrity-stat-value">
                        {formatDuration(latest.duration_ms)}
                      </strong>
                      <span className="integrity-stat-hint">Lectura sucesiva</span>
                    </dd>
                  </div>
                </dl>
              ) : (
                <div className="integrity-empty-body">
                  <p>
                    Al ejecutar una revisión se comparan las referencias de MongoDB con los
                    registros vigentes de Oracle sin modificar ni eliminar datos automáticamente.
                  </p>
                  {user.admin && (
                    <Button
                      type="button"
                      variant="outline"
                      disabled={running}
                      onClick={() => void runCheck()}
                    >
                      {running ? (
                        <LoaderCircle size={16} className="spin" aria-hidden="true" />
                      ) : (
                        <Play size={16} aria-hidden="true" />
                      )}
                      {running ? 'Revisando…' : 'Ejecutar primera revisión'}
                    </Button>
                  )}
                </div>
              )}
            </section>

            {!!latest?.findings.length && (
              <section className="integrity-section" aria-labelledby="integrity-findings-title">
                <div className="integrity-panel-header">
                  <div>
                    <div className="integrity-panel-title-row">
                      <h2 id="integrity-findings-title">Referencias por revisar</h2>
                      <span className="status-pill bad">
                        <i aria-hidden="true" />
                        {latest.issue_count === 1
                          ? '1 hallazgo'
                          : `${formatNumber(latest.issue_count)} hallazgos`}
                      </span>
                    </div>
                    <p>
                      Confirma cada hallazgo en su módulo antes de reasignarlo. Las correcciones se
                      aplican por documento y quedan registradas en auditoría.
                    </p>
                  </div>
                  {!canRepair && (
                    <span className="integrity-role-note">
                      <Lock size={14} aria-hidden="true" />
                      Solo un administrador operador puede corregir referencias
                    </span>
                  )}
                </div>

                <div className="integrity-table-container">
                  <div
                    className="integrity-desktop-table"
                    tabIndex={0}
                    role="region"
                    aria-labelledby="integrity-findings-title"
                  >
                    <table className="integrity-table">
                      <caption>Referencias inconsistentes detectadas en la última revisión</caption>
                      <thead>
                        <tr>
                          <th scope="col">Documento</th>
                          <th scope="col">Referencia</th>
                          <th scope="col">Problema</th>
                          <th scope="col" className="integrity-col-actions">
                            Acciones
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {latest.findings.map((f) => {
                          const docLabel = entityLabel(f.collection);
                          const targetLabel = entityLabel(f.target_table, true);
                          const docCount = findingsByDoc.get(`${f.collection}::${f.key}`) ?? 1;
                          const problem = findingProblem(f.kind);
                          const rowKey = `${f.collection}-${f.key}-${f.path}`;
                          return (
                            <tr key={rowKey}>
                              <td>
                                <span className="integrity-doc-name">{docLabel}</span>
                                <div className="integrity-doc-meta">
                                  <code className="integrity-code">{f.key}</code>
                                  {docCount > 1 && (
                                    <span className="integrity-group-tag">
                                      {docCount} refs en este doc.
                                    </span>
                                  )}
                                </div>
                              </td>
                              <td>
                                <div className="integrity-ref-value">
                                  <code className="integrity-code">
                                    {f.path} = {String(f.value ?? 'null')}
                                  </code>
                                </div>
                                <span className="integrity-ref-target">
                                  Destino esperado: {targetLabel}
                                </span>
                              </td>
                              <td>
                                <span className={`status-pill ${problem.tone}`}>
                                  <i aria-hidden="true" />
                                  {problem.label}
                                </span>
                              </td>
                              <td className="integrity-col-actions">
                                <div className="integrity-row-actions">
                                  {go && (
                                    <Button
                                      type="button"
                                      variant="ghost"
                                      size="sm"
                                      onClick={() =>
                                        go(
                                          `/module/${f.collection}?view=${encodeURIComponent(f.key)}`,
                                        )
                                      }
                                    >
                                      <Eye size={15} aria-hidden="true" />
                                      Ver ficha
                                      <span className="sr-only">
                                        {' '}
                                        de {docLabel} {f.key}
                                      </span>
                                    </Button>
                                  )}
                                  {canRepair && (
                                    <Button
                                      type="button"
                                      variant="outline"
                                      size="sm"
                                      onClick={() => openRepair(f)}
                                    >
                                      <Wrench size={14} aria-hidden="true" />
                                      Corregir
                                      <span className="sr-only">
                                        {' '}
                                        referencia {f.path} de {docLabel} {f.key}
                                      </span>
                                    </Button>
                                  )}
                                </div>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <ul className="integrity-mobile-list" role="list">
                    {latest.findings.map((f) => {
                      const docLabel = entityLabel(f.collection);
                      const targetLabel = entityLabel(f.target_table, true);
                      const docCount = findingsByDoc.get(`${f.collection}::${f.key}`) ?? 1;
                      const problem = findingProblem(f.kind);
                      const rowKey = `${f.collection}-${f.key}-${f.path}`;
                      return (
                        <li key={rowKey} className="integrity-mobile-item">
                          <div className="integrity-mobile-top">
                            <div>
                              <span className="integrity-doc-name">{docLabel}</span>
                              <div className="integrity-doc-meta">
                                <code className="integrity-code">{f.key}</code>
                                {docCount > 1 && (
                                  <span className="integrity-group-tag">
                                    {docCount} refs en este doc.
                                  </span>
                                )}
                              </div>
                            </div>
                            <span className={`status-pill ${problem.tone}`}>
                              <i aria-hidden="true" />
                              {problem.label}
                            </span>
                          </div>
                          <dl className="integrity-mobile-dl">
                            <div className="is-full">
                              <dt>Referencia</dt>
                              <dd>
                                <code className="integrity-code">
                                  {f.path} = {String(f.value ?? 'null')}
                                </code>
                              </dd>
                            </div>
                            <div className="is-full">
                              <dt>Destino esperado</dt>
                              <dd>{targetLabel}</dd>
                            </div>
                          </dl>
                          {(go || canRepair) && (
                            <div className="integrity-mobile-actions">
                              {go && (
                                <Button
                                  type="button"
                                  variant="ghost"
                                  onClick={() =>
                                    go(`/module/${f.collection}?view=${encodeURIComponent(f.key)}`)
                                  }
                                >
                                  <Eye size={15} aria-hidden="true" />
                                  Ver ficha
                                  <span className="sr-only">
                                    {' '}
                                    de {docLabel} {f.key}
                                  </span>
                                </Button>
                              )}
                              {canRepair && (
                                <Button
                                  type="button"
                                  variant="outline"
                                  onClick={() => openRepair(f)}
                                >
                                  <Wrench size={14} aria-hidden="true" />
                                  Corregir
                                  <span className="sr-only">
                                    {' '}
                                    referencia {f.path} de {docLabel} {f.key}
                                  </span>
                                </Button>
                              )}
                            </div>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                </div>

                {latest.issue_count > latest.findings.length && (
                  <div className="integrity-panel-footer">
                    <span>
                      Se muestran los primeros {formatNumber(latest.limit)} de{' '}
                      {formatNumber(latest.issue_count)} hallazgos. Corrígelos y vuelve a ejecutar
                      la revisión.
                    </span>
                  </div>
                )}
              </section>
            )}

            <aside className="integrity-methodology" aria-labelledby="integrity-method-title">
              <div className="integrity-methodology-lead">
                <ShieldCheck size={22} aria-hidden="true" />
                <div>
                  <h2 id="integrity-method-title">Lectura no destructiva entre Oracle y MongoDB</h2>
                  <p>
                    La revisión compara lecturas sucesivas de Oracle y MongoDB. Confirma los
                    hallazgos antes de corregirlos si hubo cambios simultáneos. No borra datos
                    automáticamente.
                  </p>
                </div>
              </div>
              {go && (
                <Button type="button" variant="outline" onClick={() => go('/audit')}>
                  Historial de cambios
                  <ArrowRight size={16} aria-hidden="true" />
                </Button>
              )}
            </aside>

            {previousRuns.length > 0 && (
              <section className="integrity-section" aria-labelledby="integrity-history-title">
                <div className="integrity-panel-header">
                  <div>
                    <h2 id="integrity-history-title">Revisiones anteriores</h2>
                    <p>Ejecuciones previas registradas en hora de Lima.</p>
                  </div>
                  <div className="integrity-panel-meta">
                    <span>{historySummary}</span>
                  </div>
                </div>

                <div className="integrity-table-container">
                  <div
                    className="integrity-desktop-table"
                    tabIndex={0}
                    role="region"
                    aria-labelledby="integrity-history-title"
                  >
                    <table className="integrity-table">
                      <caption>Historial de revisiones anteriores de consistencia</caption>
                      <thead>
                        <tr>
                          <th scope="col">Fecha y hora</th>
                          <th scope="col">Origen</th>
                          <th scope="col">Resultado</th>
                          <th scope="col" className="integrity-col-num">
                            Documentos
                          </th>
                          <th scope="col" className="integrity-col-num">
                            Referencias
                          </th>
                          <th scope="col" className="integrity-col-num">
                            Duración
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {visibleHistory.map((r) => {
                          const pill = historyPill(r);
                          const isManual = Boolean(r.actor && r.actor !== 'programador');
                          return (
                            <tr key={r.id}>
                              <td>
                                <time dateTime={r.started}>{formatDateTime(r.started)}</time>
                              </td>
                              <td
                                className={'integrity-origin-cell' + (isManual ? ' is-manual' : '')}
                              >
                                {formatOrigin(r.actor)}
                              </td>
                              <td>
                                <span className={`status-pill ${pill.tone}`}>
                                  <i aria-hidden="true" />
                                  {pill.label}
                                </span>
                              </td>
                              <td className="integrity-col-num">{formatNumber(r.documents)}</td>
                              <td className="integrity-col-num">{formatNumber(r.references)}</td>
                              <td className="integrity-col-num">{formatDuration(r.duration_ms)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <ul className="integrity-mobile-list" role="list">
                    {visibleHistory.map((r) => {
                      const pill = historyPill(r);
                      return (
                        <li key={r.id} className="integrity-mobile-item">
                          <div className="integrity-mobile-top">
                            <time dateTime={r.started} className="integrity-mobile-date">
                              {formatDateTime(r.started)}
                            </time>
                            <span className={`status-pill ${pill.tone}`}>
                              <i aria-hidden="true" />
                              {pill.label}
                            </span>
                          </div>
                          <dl className="integrity-mobile-dl">
                            <div>
                              <dt>Origen</dt>
                              <dd>{formatOrigin(r.actor)}</dd>
                            </div>
                            <div>
                              <dt>Duración</dt>
                              <dd>{formatDuration(r.duration_ms)}</dd>
                            </div>
                            <div>
                              <dt>Documentos</dt>
                              <dd>{formatNumber(r.documents)}</dd>
                            </div>
                            <div>
                              <dt>Referencias</dt>
                              <dd>{formatNumber(r.references)}</dd>
                            </div>
                          </dl>
                        </li>
                      );
                    })}
                  </ul>
                </div>

                {previousRuns.length > HISTORY_PREVIEW_COUNT && (
                  <div className="integrity-panel-footer">
                    <span>
                      Mostrando {formatNumber(visibleHistory.length)} de{' '}
                      {formatNumber(previousRuns.length)} revisiones anteriores
                    </span>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      aria-expanded={showAllHistory}
                      onClick={() => setShowAllHistory((v) => !v)}
                    >
                      {showAllHistory
                        ? 'Mostrar menos'
                        : `Ver todas (${formatNumber(previousRuns.length)})`}
                    </Button>
                  </div>
                )}
              </section>
            )}
          </>
        )}
      </div>

      <Dialog
        open={!!selected}
        onOpenChange={(open) => {
          if (!open) closeRepair();
        }}
      >
        <DialogContent className="record-dialog integrity-repair-dialog">
          <div className="integrity-repair-header">
            <DialogTitle>Reasignar referencias</DialogTitle>
            <DialogDescription>
              Comprueba el destino correcto en el módulo correspondiente. La corrección conserva el
              documento y registra los valores anteriores y nuevos en auditoría.
            </DialogDescription>
          </div>
          <form className="integrity-repair-form" onSubmit={repair} noValidate>
            <div className="integrity-repair-body">
              {selected && (
                <div className="integrity-repair-context">
                  <div>
                    <strong>{entityLabel(selected.collection)}</strong>
                    <small>
                      Documento <code className="integrity-code">{selected.key}</code>
                    </small>
                  </div>
                  <span className="status-pill neutral">
                    <i aria-hidden="true" />
                    {related.length === 1
                      ? '1 referencia afectada'
                      : `${formatNumber(related.length)} referencias afectadas`}
                  </span>
                </div>
              )}

              {repairError && (
                <div className="integrity-error" role="alert">
                  <AlertCircle size={18} aria-hidden="true" />
                  <div>
                    <strong>No se pudo aplicar la corrección</strong>
                    <p>{repairError}</p>
                  </div>
                </div>
              )}

              {related.map((f) => {
                const controlId = fieldControlId(f.path);
                const hintId = `${controlId}-hint`;
                const errorId = `${controlId}-error`;
                const targetSingular = entityLabel(f.target_table, true);
                const duplicateTarget =
                  related.filter((item) => item.target_table === f.target_table).length > 1;
                const controlLabel = duplicateTarget
                  ? `${targetSingular} (${f.path})`
                  : targetSingular;
                const fieldErr = fieldErrors[f.path];
                const problem = findingProblem(f.kind);
                const currentChoice = changes[f.path] ?? '';
                return (
                  <div className="integrity-repair-field" key={f.path}>
                    <label htmlFor={controlId}>{controlLabel}</label>
                    <p id={hintId} className="integrity-repair-hint">
                      Campo <code className="integrity-code">{f.path}</code> · Valor actual:{' '}
                      <code className="integrity-code">{String(f.value ?? 'null')}</code> ·{' '}
                      {problem.label}
                    </p>
                    <ReferenceSelect
                      id={controlId}
                      table={f.target_table}
                      label={controlLabel}
                      value={currentChoice}
                      required
                      disabled={saving}
                      invalid={!!fieldErr}
                      describedBy={fieldErr ? `${hintId} ${errorId}` : hintId}
                      onChange={(nextValue) => {
                        setChanges((prev) => ({ ...prev, [f.path]: nextValue }));
                        if (fieldErrors[f.path]) {
                          setFieldErrors((prev) => {
                            const copy = { ...prev };
                            delete copy[f.path];
                            return copy;
                          });
                        }
                      }}
                    />
                    {currentChoice && !fieldErr && (
                      <span className="integrity-repair-selected">
                        ID de destino seleccionado: {currentChoice}
                      </span>
                    )}
                    {fieldErr && (
                      <p id={errorId} className="integrity-repair-error-text" role="alert">
                        {fieldErr}
                      </p>
                    )}
                  </div>
                );
              })}

              <div className="integrity-repair-field">
                <label htmlFor={reasonId}>Motivo de la corrección</label>
                <p id={reasonHintId} className="integrity-repair-hint">
                  Explica brevemente por qué se reasigna la referencia (entre 10 y 300 caracteres).
                </p>
                <textarea
                  id={reasonId}
                  name="reason"
                  className="integrity-repair-textarea"
                  rows={3}
                  required
                  minLength={10}
                  maxLength={300}
                  disabled={saving}
                  value={reason}
                  aria-invalid={!!fieldErrors.__reason || undefined}
                  aria-describedby={
                    fieldErrors.__reason ? `${reasonHintId} ${reasonErrorId}` : reasonHintId
                  }
                  onChange={(e) => {
                    const next = e.target.value;
                    setReason(next);
                    if (fieldErrors.__reason && !validateReason(next)) {
                      setFieldErrors((prev) => {
                        const copy = { ...prev };
                        delete copy.__reason;
                        return copy;
                      });
                    }
                  }}
                  onBlur={() => {
                    if (reason.length > 0) {
                      const err = validateReason(reason);
                      setFieldErrors((prev) => {
                        const copy = { ...prev };
                        if (err) copy.__reason = err;
                        else delete copy.__reason;
                        return copy;
                      });
                    }
                  }}
                  placeholder="Ej.: Reasignación verificada en el módulo de estaciones tras migración de inventario."
                />
                <div className="integrity-repair-count">
                  <span>
                    {trimmedReasonLength < 10 ? 'Mínimo 10 caracteres' : 'Longitud válida'}
                  </span>
                  <span>{trimmedReasonLength} / 300</span>
                </div>
                {fieldErrors.__reason && (
                  <p id={reasonErrorId} className="integrity-repair-error-text" role="alert">
                    {fieldErrors.__reason}
                  </p>
                )}
              </div>
            </div>

            <div className="integrity-repair-footer">
              <Button type="button" variant="outline" disabled={saving} onClick={closeRepair}>
                Cancelar
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? <LoaderCircle size={16} className="spin" aria-hidden="true" /> : null}
                {saving ? 'Guardando…' : 'Aplicar corrección auditada'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
