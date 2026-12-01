import Select from './Select';
import { useEffect, useId, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Circle,
  CircleMinus,
  Clock,
  Eye,
  EyeOff,
  KeyRound,
  LoaderCircle,
  Pencil,
  RefreshCw,
  Search,
  ShieldCheck,
  UserPlus,
  Users,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import { api, displayName, send, type Session } from './api';

type User = {
  username: string;
  display: string;
  role: 'operator' | 'reader';
  admin: boolean;
  active: boolean;
  must_change: boolean;
};

type StatusFilter = 'all' | 'active' | 'inactive' | 'must_change';
type RoleFilter = 'all' | 'admin' | 'operator' | 'reader';

const USERNAME_PATTERN = /^[a-z][a-z0-9._-]{2,59}$/;

function formatNumber(value: number) {
  return new Intl.NumberFormat('es-PE').format(value);
}

function formatTime(date: Date) {
  return new Intl.DateTimeFormat('es-PE', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    timeZone: 'America/Lima',
  }).format(date);
}

function initialsFor(name: string) {
  const parts = displayName(name).trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return '?';
  return parts
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
    .toUpperCase();
}

function validatePasswordPolicy(password: string, username: string) {
  if (password.length < 12 || password.length > 200 || !password.trim()) {
    return 'Usa entre 12 y 200 caracteres y evita espacios únicamente.';
  }
  const cleanUser = username.trim().toLowerCase();
  if (cleanUser && password.toLowerCase().includes(cleanUser)) {
    return 'La contraseña no debe incluir el nombre de usuario.';
  }
  return '';
}

function PasswordInput({
  id,
  name,
  value,
  autoComplete,
  disabled,
  invalid,
  describedBy,
  placeholder,
  onChange,
  onBlur,
}: {
  id: string;
  name: string;
  value: string;
  autoComplete: 'current-password' | 'new-password';
  disabled: boolean;
  invalid?: boolean;
  describedBy?: string;
  placeholder?: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
}) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="access-password-input">
      <Input
        id={id}
        name={name}
        type={visible ? 'text' : 'password'}
        autoComplete={autoComplete}
        required
        minLength={autoComplete === 'new-password' ? 12 : undefined}
        maxLength={200}
        disabled={disabled}
        value={value}
        placeholder={placeholder}
        aria-invalid={invalid ? 'true' : 'false'}
        aria-describedby={describedBy}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
      />
      <button
        type="button"
        className="access-password-toggle"
        disabled={disabled}
        aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
        aria-pressed={visible}
        aria-controls={id}
        onClick={() => setVisible((v) => !v)}
      >
        {visible ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
      </button>
    </div>
  );
}

export function PasswordForm({
  user,
  onComplete,
  embedded = false,
}: {
  user: Session;
  onComplete: () => void;
  embedded?: boolean;
}) {
  const prefix = useId();
  const [current, setCurrent] = useState(''),
    [password, setPassword] = useState(''),
    [repeat, setRepeat] = useState(''),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(''),
    [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const currentId = `${prefix}-current`;
  const newId = `${prefix}-new`;
  const newHintId = `${prefix}-new-hint`;
  const newErrId = `${prefix}-new-error`;
  const currentErrId = `${prefix}-current-error`;
  const repeatId = `${prefix}-repeat`;
  const repeatErrId = `${prefix}-repeat-error`;

  const cleanUser = user.username.trim().toLowerCase();
  const lengthOk = password.length >= 12 && password.length <= 200 && Boolean(password.trim());
  const noUserOk =
    password.length > 0 && (!cleanUser || !password.toLowerCase().includes(cleanUser));
  const matchOk = password.length > 0 && repeat.length > 0 && password === repeat;

  function clearField(key: string) {
    setFieldErrors((prev) => {
      if (!prev[key]) return prev;
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');

    const nextErrors: Record<string, string> = {};
    let firstInvalidId = '';

    if (!current) {
      nextErrors.current = 'Ingresa tu contraseña actual.';
      firstInvalidId = currentId;
    }
    const policyErr = validatePasswordPolicy(password, user.username);
    if (policyErr) {
      nextErrors.password = policyErr;
      if (!firstInvalidId) firstInvalidId = newId;
    }
    if (!repeat) {
      nextErrors.repeat = 'Repite la nueva contraseña para confirmarla.';
      if (!firstInvalidId) firstInvalidId = repeatId;
    } else if (password !== repeat) {
      nextErrors.repeat = 'Las contraseñas nuevas no coinciden.';
      if (!firstInvalidId) firstInvalidId = repeatId;
    }

    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      if (firstInvalidId) document.getElementById(firstInvalidId)?.focus();
      return;
    }

    setFieldErrors({});
    setBusy(true);
    try {
      await api('/auth/password', { method: 'POST', body: send({ current, password }) });
      onComplete();
    } catch (e) {
      setError((e as Error).message || 'No se pudo actualizar la contraseña.');
    } finally {
      setBusy(false);
    }
  }

  const card = (
    <section className="access-password-card" aria-labelledby={`${prefix}-title`}>
      <header className="access-password-header">
        {embedded ? (
          <h2 id={`${prefix}-title`}>Cambiar contraseña</h2>
        ) : (
          <h1 id={`${prefix}-title`}>
            {user.must_change ? 'Cambia tu contraseña inicial' : 'Cambiar contraseña'}
          </h1>
        )}
        <p>
          Al guardar se cerrarán todas tus sesiones activas; inicia sesión nuevamente con la clave
          nueva.
        </p>
        {!embedded && (
          <div className="access-password-identity">
            <strong>{displayName(user.display)}</strong>
            <span aria-hidden="true">·</span>
            <code className="access-username">{user.username}</code>
          </div>
        )}
      </header>

      <form className="access-password-form" onSubmit={submit} noValidate>
        {error && (
          <div className="access-error" role="alert">
            <AlertCircle size={19} aria-hidden="true" />
            <div>
              <strong>No se pudo guardar la contraseña</strong>
              <p>{error}</p>
            </div>
          </div>
        )}

        <div className="access-field">
          <label htmlFor={currentId}>Contraseña actual</label>
          <PasswordInput
            id={currentId}
            name="current"
            autoComplete="current-password"
            disabled={busy}
            value={current}
            invalid={!!fieldErrors.current}
            describedBy={fieldErrors.current ? currentErrId : undefined}
            onChange={(val) => {
              setCurrent(val);
              if (val) clearField('current');
            }}
          />
          {fieldErrors.current && (
            <p id={currentErrId} className="access-field-error">
              {fieldErrors.current}
            </p>
          )}
        </div>

        <div className="access-field">
          <label htmlFor={newId}>Nueva contraseña</label>
          <p id={newHintId} className="access-field-hint">
            Entre 12 y 200 caracteres, sin incluir tu nombre de usuario.
          </p>
          <PasswordInput
            id={newId}
            name="password"
            autoComplete="new-password"
            disabled={busy}
            value={password}
            invalid={!!fieldErrors.password}
            describedBy={fieldErrors.password ? `${newHintId} ${newErrId}` : newHintId}
            onChange={(val) => {
              setPassword(val);
              if (!validatePasswordPolicy(val, user.username)) clearField('password');
              if (repeat && val === repeat) clearField('repeat');
            }}
            onBlur={() => {
              if (password.length > 0) {
                const err = validatePasswordPolicy(password, user.username);
                if (err) setFieldErrors((prev) => ({ ...prev, password: err }));
              }
            }}
          />
          {fieldErrors.password && (
            <p id={newErrId} className="access-field-error">
              {fieldErrors.password}
            </p>
          )}
        </div>

        <div className="access-field">
          <label htmlFor={repeatId}>Repite la nueva contraseña</label>
          <PasswordInput
            id={repeatId}
            name="repeat"
            autoComplete="new-password"
            disabled={busy}
            value={repeat}
            invalid={!!fieldErrors.repeat}
            describedBy={fieldErrors.repeat ? repeatErrId : undefined}
            onChange={(val) => {
              setRepeat(val);
              if (val === password) clearField('repeat');
            }}
            onBlur={() => {
              if (repeat.length > 0 && repeat !== password) {
                setFieldErrors((prev) => ({
                  ...prev,
                  repeat: 'Las contraseñas nuevas no coinciden.',
                }));
              }
            }}
          />
          {fieldErrors.repeat && (
            <p id={repeatErrId} className="access-field-error">
              {fieldErrors.repeat}
            </p>
          )}
        </div>

        <ul className="access-password-checklist" role="list" aria-label="Requisitos de la clave">
          <li className={'access-check-item' + (lengthOk ? ' is-met' : '')}>
            {lengthOk ? (
              <CheckCircle2 size={14} aria-hidden="true" />
            ) : (
              <Circle size={14} aria-hidden="true" />
            )}
            <span>12 a 200 caracteres</span>
          </li>
          <li className={'access-check-item' + (noUserOk ? ' is-met' : '')}>
            {noUserOk ? (
              <CheckCircle2 size={14} aria-hidden="true" />
            ) : (
              <Circle size={14} aria-hidden="true" />
            )}
            <span>Sin incluir tu usuario</span>
          </li>
          <li className={'access-check-item' + (matchOk ? ' is-met' : '')}>
            {matchOk ? (
              <CheckCircle2 size={14} aria-hidden="true" />
            ) : (
              <Circle size={14} aria-hidden="true" />
            )}
            <span>Las claves coinciden</span>
          </li>
        </ul>

        <Button disabled={busy} type="submit">
          {busy ? <LoaderCircle size={16} className="spin" aria-hidden="true" /> : null}
          {busy ? 'Guardando…' : 'Guardar contraseña y cerrar sesiones'}
        </Button>
      </form>
    </section>
  );

  return embedded ? card : <div className="access-password-shell">{card}</div>;
}

export function AccountView({
  user,
  onComplete,
  go,
}: {
  user: Session;
  onComplete: () => void;
  go?: (path: string) => void;
}) {
  const cleanName = displayName(user.display);
  return (
    <div className="account-view">
      <header className="account-heading">
        <h1>Mi cuenta</h1>
        <p>Perfil, permisos asignados y seguridad de acceso.</p>
      </header>

      <div className="account-grid">
        <section className="account-profile" aria-labelledby="account-profile-title">
          <div className="account-profile-head">
            <span
              className={'account-profile-avatar' + (user.admin ? ' is-admin' : '')}
              aria-hidden="true"
            >
              {initialsFor(user.display)}
            </span>
            <div className="account-profile-identity">
              <h2 id="account-profile-title">{cleanName}</h2>
              <code className="access-username">{user.username}</code>
            </div>
          </div>

          <dl className="account-facts">
            <div className="account-fact">
              <dt>Permisos de operación</dt>
              <dd>
                <span className="account-fact-primary">
                  {user.role === 'operator' ? 'Operador' : 'Solo consulta'}
                </span>
                <span className="account-fact-sub">
                  {user.role === 'operator'
                    ? 'Puede crear, editar y eliminar registros.'
                    : 'Lectura de módulos, expedientes y reportes.'}
                </span>
              </dd>
            </div>
            {user.admin && (
              <div className="account-fact">
                <dt>Administración</dt>
                <dd>
                  <span className="access-admin-inline">
                    <ShieldCheck size={15} aria-hidden="true" />
                    Administra accesos y consistencia
                  </span>
                </dd>
              </div>
            )}
            <div className="account-fact">
              <dt>Sesión</dt>
              <dd>
                <span className="access-state-inline is-active">
                  <CheckCircle2 size={15} aria-hidden="true" />
                  Activa
                </span>
              </dd>
            </div>
          </dl>

          <div className="account-profile-footer">
            {user.admin && go ? (
              <button type="button" className="account-profile-link" onClick={() => go('/users')}>
                Gestionar usuarios y accesos
                <ArrowRight size={14} aria-hidden="true" />
              </button>
            ) : (
              <span>Los cambios de nombre o permisos los gestiona un administrador.</span>
            )}
          </div>
        </section>

        <PasswordForm user={user} onComplete={onComplete} embedded />
      </div>
    </div>
  );
}

export default function Access({
  currentUser,
  go,
}: {
  currentUser?: Session;
  go?: (path: string) => void;
}) {
  const [rows, setRows] = useState<User[]>([]),
    [loaded, setLoaded] = useState(false),
    [loading, setLoading] = useState(true),
    [readAt, setReadAt] = useState<Date>(),
    [pageError, setPageError] = useState(''),
    [notice, setNotice] = useState(''),
    [busy, setBusy] = useState(false);

  const [query, setQuery] = useState(''),
    [statusFilter, setStatusFilter] = useState<StatusFilter>('all'),
    [roleFilter, setRoleFilter] = useState<RoleFilter>('all');

  const [editing, setEditing] = useState<User | null>(),
    [reset, setReset] = useState<User>(),
    [dialogError, setDialogError] = useState(''),
    [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const [username, setUsername] = useState(''),
    [display, setDisplay] = useState(''),
    [role, setRole] = useState<'operator' | 'reader'>('reader'),
    [admin, setAdmin] = useState(false),
    [active, setActive] = useState(true),
    [password, setPassword] = useState('');

  const activeFetch = useRef<AbortController | null>(null);
  const dialogPrefix = useId();

  async function load(preserveNotice = false) {
    activeFetch.current?.abort();
    const controller = new AbortController();
    activeFetch.current = controller;
    setLoading(true);
    if (!preserveNotice) setNotice('');
    try {
      const result = await api<{ rows: User[] }>('/users', { signal: controller.signal });
      if (controller.signal.aborted) return;
      setRows(result.rows);
      setLoaded(true);
      setReadAt(new Date());
      setPageError('');
    } catch (e) {
      if (!controller.signal.aborted) {
        setPageError((e as Error).message || 'No se pudo consultar la lista de usuarios.');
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

  const stats = useMemo(() => {
    let activeCount = 0;
    let activeAdmins = 0;
    let activeOperators = 0;
    let activeReaders = 0;
    let pendingChange = 0;
    for (const u of rows) {
      if (u.active) {
        activeCount++;
        if (u.admin) activeAdmins++;
        if (u.role === 'operator') activeOperators++;
        else activeReaders++;
      }
      if (u.must_change) pendingChange++;
    }
    return {
      total: rows.length,
      activeCount,
      inactiveCount: rows.length - activeCount,
      activeAdmins,
      activeOperators,
      activeReaders,
      pendingChange,
    };
  }, [rows]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return rows.filter((u) => {
      if (q) {
        const clean = displayName(u.display).toLowerCase();
        if (!clean.includes(q) && !u.username.toLowerCase().includes(q)) return false;
      }
      if (statusFilter === 'active' && !u.active) return false;
      if (statusFilter === 'inactive' && u.active) return false;
      if (statusFilter === 'must_change' && !u.must_change) return false;
      if (roleFilter === 'admin' && !u.admin) return false;
      if (roleFilter === 'operator' && u.role !== 'operator') return false;
      if (roleFilter === 'reader' && u.role !== 'reader') return false;
      return true;
    });
  }, [rows, query, statusFilter, roleFilter]);

  const hasFilters = Boolean(query.trim() || statusFilter !== 'all' || roleFilter !== 'all');

  function clearFilters() {
    setQuery('');
    setStatusFilter('all');
    setRoleFilter('all');
  }

  function clearFieldError(key: string) {
    setFieldErrors((prev) => {
      if (!prev[key]) return prev;
      const copy = { ...prev };
      delete copy[key];
      return copy;
    });
  }

  function openAccountDialog(user: User | null) {
    setEditing(user);
    setUsername(user?.username ?? '');
    setDisplay(user ? displayName(user.display) : '');
    setRole(user?.role ?? 'reader');
    setAdmin(user?.admin ?? false);
    setActive(user?.active ?? true);
    setPassword('');
    setDialogError('');
    setFieldErrors({});
  }

  function closeAccountDialog() {
    if (busy) return;
    setEditing(undefined);
    setPassword('');
    setDialogError('');
    setFieldErrors({});
  }

  function openResetDialog(user: User) {
    setReset(user);
    setPassword('');
    setDialogError('');
    setFieldErrors({});
  }

  function closeResetDialog() {
    if (busy) return;
    setReset(undefined);
    setPassword('');
    setDialogError('');
    setFieldErrors({});
  }

  const usernameId = `${dialogPrefix}-username`;
  const usernameHintId = `${dialogPrefix}-username-hint`;
  const usernameErrId = `${dialogPrefix}-username-error`;
  const displayId = `${dialogPrefix}-display`;
  const displayErrId = `${dialogPrefix}-display-error`;
  const roleId = `${dialogPrefix}-role`;
  const createPassId = `${dialogPrefix}-create-password`;
  const createPassHintId = `${dialogPrefix}-create-password-hint`;
  const createPassErrId = `${dialogPrefix}-create-password-error`;
  const resetPassId = `${dialogPrefix}-reset-password`;
  const resetPassHintId = `${dialogPrefix}-reset-password-hint`;
  const resetPassErrId = `${dialogPrefix}-reset-password-error`;

  function validateUsername(value: string) {
    const clean = value.trim().toLowerCase();
    if (!USERNAME_PATTERN.test(clean)) {
      return 'Usa de 3 a 60 caracteres: inicia con letra minúscula y continúa con letras, números, punto, guion o guion bajo.';
    }
    return '';
  }

  function validateDisplay(value: string) {
    const clean = value.trim();
    if (clean.length < 2 || clean.length > 120) {
      return 'Ingresa un nombre de entre 2 y 120 caracteres.';
    }
    return '';
  }

  async function submitAccount(e: FormEvent) {
    e.preventDefault();
    setDialogError('');

    const nextErrors: Record<string, string> = {};
    let firstInvalidId = '';

    if (!editing) {
      const userErr = validateUsername(username);
      if (userErr) {
        nextErrors.username = userErr;
        firstInvalidId = usernameId;
      }
    }
    const nameErr = validateDisplay(display);
    if (nameErr) {
      nextErrors.display = nameErr;
      if (!firstInvalidId) firstInvalidId = displayId;
    }
    if (!editing) {
      const passErr = validatePasswordPolicy(password, username);
      if (passErr) {
        nextErrors.password = passErr;
        if (!firstInvalidId) firstInvalidId = createPassId;
      }
    }

    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      if (firstInvalidId) document.getElementById(firstInvalidId)?.focus();
      return;
    }

    setFieldErrors({});
    setBusy(true);
    try {
      if (editing) {
        await api('/users/' + encodeURIComponent(editing.username), {
          method: 'PUT',
          body: send({ display: display.trim(), role, admin, active }),
        });
      } else {
        await api('/users', {
          method: 'POST',
          body: send({
            username: username.trim().toLowerCase(),
            display: display.trim(),
            role,
            admin,
            password,
          }),
        });
      }
      setEditing(undefined);
      setPassword('');
      setNotice(
        editing
          ? 'Cuenta actualizada; sus sesiones activas fueron revocadas.'
          : 'Cuenta creada. Comparte la clave inicial de forma privada; deberá cambiarla al ingresar.',
      );
      await load(true);
    } catch (e) {
      setDialogError((e as Error).message || 'No se pudo guardar la cuenta.');
    } finally {
      setBusy(false);
    }
  }

  async function restorePassword(e: FormEvent) {
    e.preventDefault();
    if (!reset) return;
    setDialogError('');

    const passErr = validatePasswordPolicy(password, reset.username);
    if (passErr) {
      setFieldErrors({ resetPassword: passErr });
      document.getElementById(resetPassId)?.focus();
      return;
    }

    setFieldErrors({});
    setBusy(true);
    try {
      await api('/users/' + encodeURIComponent(reset.username) + '/password', {
        method: 'POST',
        body: send({ password }),
      });
      setReset(undefined);
      setPassword('');
      setNotice(
        'Clave restablecida; sesiones revocadas y cambio obligatorio en el próximo ingreso.',
      );
      await load(true);
    } catch (e) {
      setDialogError((e as Error).message || 'No se pudo restablecer la contraseña.');
    } finally {
      setBusy(false);
    }
  }

  const isLastActiveAdmin = Boolean(editing?.active && editing?.admin && stats.activeAdmins <= 1);

  return (
    <div className="access-view">
      <header className="access-heading">
        <div>
          <h1>Usuarios y accesos</h1>
          <p className="access-heading-lead">
            Una cuenta por persona para identificar los cambios realizados.
          </p>
          <div className="access-meta-line">
            <span className="access-meta-item">
              <Users size={14} aria-hidden="true" />
              {loaded
                ? stats.total === 1
                  ? '1 cuenta registrada'
                  : `${formatNumber(stats.total)} cuentas registradas`
                : 'Consultando cuentas…'}
            </span>
            {readAt && (
              <span className="access-meta-item">
                <Clock size={14} aria-hidden="true" />
                Última consulta: <time dateTime={readAt.toISOString()}>
                  {formatTime(readAt)}
                </time>{' '}
                (Lima)
              </span>
            )}
          </div>
        </div>
        <div className="access-heading-actions">
          <Button
            type="button"
            variant="outline"
            disabled={loading || busy}
            onClick={() => void load()}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} aria-hidden="true" />
            {loading && loaded ? 'Actualizando…' : 'Actualizar'}
          </Button>
          <Button type="button" disabled={busy} onClick={() => openAccountDialog(null)}>
            <UserPlus size={16} aria-hidden="true" />
            Crear usuario
          </Button>
        </div>
      </header>

      {notice && (
        <div className="access-notice" role="status">
          <CheckCircle2 size={19} aria-hidden="true" />
          <p>{notice}</p>
          <button
            type="button"
            className="access-notice-dismiss"
            aria-label="Cerrar aviso"
            onClick={() => setNotice('')}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      )}

      {pageError && editing === undefined && !reset && (
        <div className="access-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" />
          <div>
            <strong>
              {loaded
                ? 'No se pudo actualizar la lista de cuentas'
                : 'No se pudo cargar las cuentas de usuario'}
            </strong>
            <p>{pageError}</p>
            {loaded && <p>Se conservan los datos de la última consulta correcta.</p>}
          </div>
          <Button type="button" variant="outline" disabled={loading} onClick={() => void load()}>
            Reintentar
          </Button>
        </div>
      )}

      <div aria-busy={loading}>
        {loading && !loaded ? (
          <div className="access-loading" aria-hidden="true">
            <div className="access-skeleton-panel">
              <div className="access-skeleton-grid">
                <div className="access-skeleton-cell" />
                <div className="access-skeleton-cell" />
                <div className="access-skeleton-cell" />
                <div className="access-skeleton-cell" />
              </div>
            </div>
            <div className="access-skeleton-panel">
              <div className="access-skeleton-row" />
              <div className="access-skeleton-row" />
              <div className="access-skeleton-row" />
            </div>
          </div>
        ) : (
          <>
            <section className="access-summary" aria-label="Resumen de cuentas">
              <dl className="access-stats">
                <div className="access-stat">
                  <dt>Cuentas activas</dt>
                  <dd>
                    <strong className="access-stat-value is-good">
                      {formatNumber(stats.activeCount)}
                    </strong>
                    <span className="access-stat-hint">
                      {stats.inactiveCount > 0
                        ? `${formatNumber(stats.inactiveCount)} ${stats.inactiveCount === 1 ? 'desactivada' : 'desactivadas'}`
                        : 'Sin cuentas desactivadas'}
                    </span>
                  </dd>
                </div>
                <div className="access-stat">
                  <dt>Administradores activos</dt>
                  <dd>
                    <strong className="access-stat-value">
                      {formatNumber(stats.activeAdmins)}
                    </strong>
                    <span className="access-stat-hint">Gestionan accesos y consistencia</span>
                  </dd>
                </div>
                <div className="access-stat">
                  <dt>Operadores activos</dt>
                  <dd>
                    <strong className="access-stat-value">
                      {formatNumber(stats.activeOperators)}
                    </strong>
                    <span className="access-stat-hint">
                      {stats.activeReaders === 1
                        ? '1 cuenta de solo consulta'
                        : `${formatNumber(stats.activeReaders)} de solo consulta`}
                    </span>
                  </dd>
                </div>
                <div className="access-stat">
                  <dt>Cambio de clave pendiente</dt>
                  <dd>
                    <strong
                      className={
                        'access-stat-value' + (stats.pendingChange > 0 ? ' is-warn' : ' is-good')
                      }
                    >
                      {formatNumber(stats.pendingChange)}
                    </strong>
                    <span className="access-stat-hint">
                      {stats.pendingChange > 0
                        ? 'Obligatorio en el próximo ingreso'
                        : 'Todas con clave personal'}
                    </span>
                  </dd>
                </div>
              </dl>
            </section>

            <section className="access-directory" aria-labelledby="access-directory-title">
              <h2 id="access-directory-title" className="sr-only">
                Directorio de cuentas
              </h2>
              <search>
                <div className="access-toolbar">
                  <div className="access-search-wrap">
                    <Search size={17} aria-hidden="true" />
                    <input
                      type="search"
                      className="access-search-input"
                      aria-label="Buscar por nombre o usuario"
                      placeholder="Buscar por nombre o usuario…"
                      value={query}
                      maxLength={120}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                    {query && (
                      <button
                        type="button"
                        className="access-search-clear"
                        aria-label="Limpiar búsqueda"
                        onClick={() => setQuery('')}
                      >
                        <X size={15} aria-hidden="true" />
                      </button>
                    )}
                  </div>
                  <div className="access-filter-controls">
                    <Select
                      aria-label="Filtrar por estado de cuenta"
                      value={statusFilter}
                      onChange={(e) => setStatusFilter(e.target.value as StatusFilter)}
                    >
                      <option value="all">Todos los estados</option>
                      <option value="active">Activas</option>
                      <option value="inactive">Desactivadas</option>
                      <option value="must_change">Cambio de clave pendiente</option>
                    </Select>
                    <Select
                      aria-label="Filtrar por permisos"
                      value={roleFilter}
                      onChange={(e) => setRoleFilter(e.target.value as RoleFilter)}
                    >
                      <option value="all">Todos los permisos</option>
                      <option value="admin">Administración</option>
                      <option value="operator">Operador</option>
                      <option value="reader">Solo consulta</option>
                    </Select>
                  </div>
                </div>
              </search>

              {hasFilters && (
                <div className="access-filter-status">
                  <span>
                    Mostrando <strong>{formatNumber(filtered.length)}</strong> de{' '}
                    {formatNumber(rows.length)} cuentas
                  </span>
                  <Button type="button" variant="ghost" size="sm" onClick={clearFilters}>
                    <X size={14} aria-hidden="true" />
                    Limpiar filtros
                  </Button>
                </div>
              )}

              {filtered.length === 0 ? (
                <div className="access-empty">
                  <Users size={28} aria-hidden="true" />
                  <h2>
                    {hasFilters
                      ? 'No encontramos cuentas con estos filtros'
                      : 'Todavía no hay cuentas registradas'}
                  </h2>
                  <p>
                    {hasFilters
                      ? 'Prueba con otro término de búsqueda o restablece los filtros activos.'
                      : 'Crea una cuenta individual para cada persona que accede a la plataforma.'}
                  </p>
                  {hasFilters ? (
                    <Button type="button" variant="outline" onClick={clearFilters}>
                      Limpiar filtros
                    </Button>
                  ) : (
                    <Button type="button" variant="outline" onClick={() => openAccountDialog(null)}>
                      <UserPlus size={16} aria-hidden="true" />
                      Crear primera cuenta
                    </Button>
                  )}
                </div>
              ) : (
                <div className="access-table-container">
                  <div
                    className="access-desktop-table"
                    tabIndex={0}
                    role="region"
                    aria-labelledby="access-directory-title"
                  >
                    <table className="access-table">
                      <caption>Cuentas de usuario, permisos y estado de acceso</caption>
                      <thead>
                        <tr>
                          <th scope="col">Persona y usuario</th>
                          <th scope="col">Permisos</th>
                          <th scope="col">Estado</th>
                          <th scope="col" className="access-col-actions">
                            Acciones
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {filtered.map((u) => {
                          const cleanName = displayName(u.display);
                          const isSelf = currentUser?.username === u.username;
                          return (
                            <tr key={u.username} className={u.active ? undefined : 'is-inactive'}>
                              <td>
                                <div className="access-person">
                                  <span
                                    className={
                                      'access-avatar' +
                                      (!u.active ? ' is-inactive' : u.admin ? ' is-admin' : '')
                                    }
                                    aria-hidden="true"
                                  >
                                    {initialsFor(u.display)}
                                  </span>
                                  <div className="access-person-copy">
                                    <div className="access-person-name-row">
                                      <span className="access-person-name">{cleanName}</span>
                                      {isSelf && (
                                        <span className="access-self-note">
                                          <span className="access-self-dot" aria-hidden="true">
                                            ·{' '}
                                          </span>
                                          Tu cuenta
                                        </span>
                                      )}
                                    </div>
                                    <code className="access-username">{u.username}</code>
                                  </div>
                                </div>
                              </td>
                              <td>
                                <div className="access-inline-group">
                                  <span className="access-role-primary">
                                    {u.role === 'operator' ? 'Operador' : 'Solo consulta'}
                                  </span>
                                  {u.admin && (
                                    <>
                                      <span className="access-inline-sep" aria-hidden="true">
                                        |
                                      </span>
                                      <span className="access-admin-inline">
                                        <ShieldCheck size={14} aria-hidden="true" />
                                        Administra accesos
                                      </span>
                                    </>
                                  )}
                                </div>
                              </td>
                              <td>
                                <div className="access-inline-group">
                                  <span
                                    className={
                                      'access-state-inline ' +
                                      (u.active ? 'is-active' : 'is-inactive')
                                    }
                                  >
                                    {u.active ? (
                                      <CheckCircle2 size={15} aria-hidden="true" />
                                    ) : (
                                      <CircleMinus size={15} aria-hidden="true" />
                                    )}
                                    {u.active ? 'Activa' : 'Desactivada'}
                                  </span>
                                  {u.must_change && (
                                    <>
                                      <span className="access-inline-sep" aria-hidden="true">
                                        |
                                      </span>
                                      <span className="access-state-inline is-pending">
                                        <KeyRound size={14} aria-hidden="true" />
                                        Clave pendiente
                                      </span>
                                    </>
                                  )}
                                </div>
                              </td>
                              <td className="access-col-actions">
                                <div className="access-row-actions">
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    className="access-action-primary"
                                    onClick={() => openAccountDialog(u)}
                                  >
                                    <Pencil size={14} aria-hidden="true" />
                                    Editar
                                    <span className="sr-only"> cuenta de {cleanName}</span>
                                  </Button>
                                  <span className="access-inline-sep" aria-hidden="true">
                                    |
                                  </span>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    className="access-action-secondary"
                                    onClick={() => openResetDialog(u)}
                                  >
                                    <KeyRound size={14} aria-hidden="true" />
                                    Restablecer clave
                                    <span className="sr-only"> de {cleanName}</span>
                                  </Button>
                                </div>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <ul className="access-mobile-list" role="list">
                    {filtered.map((u) => {
                      const cleanName = displayName(u.display);
                      const isSelf = currentUser?.username === u.username;
                      return (
                        <li
                          key={u.username}
                          className={'access-mobile-item' + (u.active ? '' : ' is-inactive')}
                        >
                          <div className="access-mobile-top">
                            <div className="access-person">
                              <span
                                className={
                                  'access-avatar' +
                                  (!u.active ? ' is-inactive' : u.admin ? ' is-admin' : '')
                                }
                                aria-hidden="true"
                              >
                                {initialsFor(u.display)}
                              </span>
                              <div className="access-person-copy">
                                <div className="access-person-name-row">
                                  <span className="access-person-name">{cleanName}</span>
                                  {isSelf && (
                                    <span className="access-self-note">
                                      <span className="access-self-dot" aria-hidden="true">
                                        ·{' '}
                                      </span>
                                      Tu cuenta
                                    </span>
                                  )}
                                </div>
                                <code className="access-username">{u.username}</code>
                              </div>
                            </div>
                            <span
                              className={
                                'access-state-inline ' + (u.active ? 'is-active' : 'is-inactive')
                              }
                            >
                              {u.active ? (
                                <CheckCircle2 size={15} aria-hidden="true" />
                              ) : (
                                <CircleMinus size={15} aria-hidden="true" />
                              )}
                              {u.active ? 'Activa' : 'Desactivada'}
                            </span>
                          </div>
                          <dl className="access-mobile-dl">
                            <div>
                              <dt>Permisos</dt>
                              <dd>
                                <div className="access-inline-group">
                                  <span>
                                    {u.role === 'operator' ? 'Operador' : 'Solo consulta'}
                                  </span>
                                  {u.admin && (
                                    <>
                                      <span className="access-inline-sep" aria-hidden="true">
                                        |
                                      </span>
                                      <span className="access-admin-inline">
                                        <ShieldCheck size={13} aria-hidden="true" />
                                        Administra accesos
                                      </span>
                                    </>
                                  )}
                                </div>
                              </dd>
                            </div>
                            <div>
                              <dt>Contraseña</dt>
                              <dd>
                                {u.must_change ? (
                                  <span className="access-state-inline is-pending">
                                    <KeyRound size={13} aria-hidden="true" />
                                    Clave pendiente
                                  </span>
                                ) : (
                                  'Actualizada'
                                )}
                              </dd>
                            </div>
                          </dl>
                          <div className="access-mobile-actions">
                            <Button
                              type="button"
                              variant="ghost"
                              className="access-action-primary"
                              onClick={() => openAccountDialog(u)}
                            >
                              <Pencil size={14} aria-hidden="true" />
                              Editar
                              <span className="sr-only"> cuenta de {cleanName}</span>
                            </Button>
                            <span className="access-inline-sep" aria-hidden="true">
                              |
                            </span>
                            <Button
                              type="button"
                              variant="ghost"
                              className="access-action-secondary"
                              onClick={() => openResetDialog(u)}
                            >
                              <KeyRound size={14} aria-hidden="true" />
                              Restablecer clave
                              <span className="sr-only"> de {cleanName}</span>
                            </Button>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
            </section>

            <aside className="access-policy" aria-labelledby="access-policy-title">
              <div className="access-policy-lead">
                <ShieldCheck size={22} aria-hidden="true" />
                <div>
                  <h2 id="access-policy-title">
                    Conservación de identidad y revocación de sesiones
                  </h2>
                  <p>
                    Los nombres de usuario se conservan en el historial. Las cuentas se desactivan;
                    no se eliminan. Los cambios de permisos cierran sus sesiones.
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
          </>
        )}
      </div>

      <Dialog
        open={editing !== undefined}
        onOpenChange={(open) => {
          if (!open) closeAccountDialog();
        }}
      >
        <DialogContent className="record-dialog access-dialog">
          <div className="access-dialog-header">
            <DialogTitle>{editing ? 'Editar cuenta' : 'Crear cuenta individual'}</DialogTitle>
            <DialogDescription>
              {editing
                ? 'Actualiza el nombre, los permisos o el estado. Al guardar se cerrarán las sesiones activas de la cuenta.'
                : 'Asigna una cuenta personal con permisos según las tareas de la persona.'}
            </DialogDescription>
          </div>

          <form className="access-dialog-form" onSubmit={submitAccount} noValidate>
            <div className="access-dialog-body">
              {editing && (
                <div className="access-dialog-context">
                  <span
                    className={
                      'access-avatar' +
                      (!editing.active ? ' is-inactive' : editing.admin ? ' is-admin' : '')
                    }
                    aria-hidden="true"
                  >
                    {initialsFor(editing.display)}
                  </span>
                  <div>
                    <strong>{displayName(editing.display)}</strong>
                    <small>
                      Usuario <code className="access-username">{editing.username}</code>
                    </small>
                  </div>
                </div>
              )}

              {dialogError && (
                <div className="access-error" role="alert">
                  <AlertCircle size={18} aria-hidden="true" />
                  <div>
                    <strong>No se pudo guardar la cuenta</strong>
                    <p>{dialogError}</p>
                  </div>
                </div>
              )}

              {!editing && (
                <div className="access-field">
                  <label htmlFor={usernameId}>Usuario</label>
                  <p id={usernameHintId} className="access-field-hint">
                    Identificador único en minúsculas (3 a 60 caracteres, ej. nombre.apellido).
                  </p>
                  <Input
                    id={usernameId}
                    name="username"
                    value={username}
                    disabled={busy}
                    required
                    autoCapitalize="none"
                    autoCorrect="off"
                    spellCheck={false}
                    pattern="[a-z][a-z0-9._-]{2,59}"
                    maxLength={60}
                    placeholder="nombre.apellido"
                    aria-invalid={fieldErrors.username ? 'true' : 'false'}
                    aria-describedby={
                      fieldErrors.username ? `${usernameHintId} ${usernameErrId}` : usernameHintId
                    }
                    onChange={(e) => {
                      const next = e.target.value;
                      setUsername(next);
                      if (!validateUsername(next)) clearFieldError('username');
                    }}
                    onBlur={() => {
                      if (username.length > 0) {
                        const err = validateUsername(username);
                        if (err) setFieldErrors((prev) => ({ ...prev, username: err }));
                      }
                    }}
                  />
                  {fieldErrors.username && (
                    <p id={usernameErrId} className="access-field-error">
                      {fieldErrors.username}
                    </p>
                  )}
                </div>
              )}

              <div className="access-field">
                <label htmlFor={displayId}>Nombre de la persona</label>
                <Input
                  id={displayId}
                  name="display"
                  value={display}
                  disabled={busy}
                  required
                  minLength={2}
                  maxLength={120}
                  placeholder="Ej. Ana Quispe Morales"
                  aria-invalid={fieldErrors.display ? 'true' : 'false'}
                  aria-describedby={fieldErrors.display ? displayErrId : undefined}
                  onChange={(e) => {
                    const next = e.target.value;
                    setDisplay(next);
                    if (!validateDisplay(next)) clearFieldError('display');
                  }}
                  onBlur={() => {
                    if (display.length > 0) {
                      const err = validateDisplay(display);
                      if (err) setFieldErrors((prev) => ({ ...prev, display: err }));
                    }
                  }}
                />
                {fieldErrors.display && (
                  <p id={displayErrId} className="access-field-error">
                    {fieldErrors.display}
                  </p>
                )}
              </div>

              <div className="access-field">
                <label htmlFor={roleId}>Permisos de operación</label>
                <Select
                  id={roleId}
                  aria-label="Permisos de operación"
                  value={role}
                  disabled={busy}
                  onChange={(e) => setRole(e.target.value as 'operator' | 'reader')}
                >
                  <option value="reader">Solo consulta (lectura y reportes)</option>
                  <option value="operator">Operador (crear, editar y eliminar registros)</option>
                </Select>
              </div>

              <div className="access-toggle-group">
                <label className="access-toggle-card">
                  <input
                    type="checkbox"
                    checked={admin}
                    disabled={busy}
                    onChange={(e) => setAdmin(e.target.checked)}
                  />
                  <span className="access-toggle-copy">
                    <strong>Administrar accesos y consistencia</strong>
                    <span>
                      Permite gestionar cuentas de usuario y ejecutar revisiones entre motores.
                      {isLastActiveAdmin
                        ? ' Debe permanecer al menos un administrador activo.'
                        : ''}
                    </span>
                  </span>
                </label>

                {editing && (
                  <label className="access-toggle-card">
                    <input
                      type="checkbox"
                      checked={active}
                      disabled={busy}
                      onChange={(e) => setActive(e.target.checked)}
                    />
                    <span className="access-toggle-copy">
                      <strong>Cuenta activa</strong>
                      <span>
                        Desactivar la cuenta bloquea nuevos accesos y conserva su trazabilidad en el
                        historial.
                      </span>
                    </span>
                  </label>
                )}
              </div>

              {!editing && (
                <div className="access-field">
                  <label htmlFor={createPassId}>Contraseña inicial</label>
                  <p id={createPassHintId} className="access-field-hint">
                    Entre 12 y 200 caracteres, sin incluir el usuario. Deberá cambiarla en su primer
                    ingreso.
                  </p>
                  <PasswordInput
                    id={createPassId}
                    name="password"
                    autoComplete="new-password"
                    disabled={busy}
                    value={password}
                    invalid={!!fieldErrors.password}
                    describedBy={
                      fieldErrors.password
                        ? `${createPassHintId} ${createPassErrId}`
                        : createPassHintId
                    }
                    onChange={(val) => {
                      setPassword(val);
                      if (!validatePasswordPolicy(val, username)) clearFieldError('password');
                    }}
                    onBlur={() => {
                      if (password.length > 0) {
                        const err = validatePasswordPolicy(password, username);
                        if (err) setFieldErrors((prev) => ({ ...prev, password: err }));
                      }
                    }}
                  />
                  {fieldErrors.password && (
                    <p id={createPassErrId} className="access-field-error">
                      {fieldErrors.password}
                    </p>
                  )}
                </div>
              )}
            </div>

            <div className="access-dialog-footer">
              <Button type="button" variant="outline" disabled={busy} onClick={closeAccountDialog}>
                Cancelar
              </Button>
              <Button disabled={busy} type="submit">
                {busy ? <LoaderCircle size={16} className="spin" aria-hidden="true" /> : null}
                {busy ? 'Guardando…' : editing ? 'Guardar cambios' : 'Crear cuenta'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog
        open={!!reset}
        onOpenChange={(open) => {
          if (!open) closeResetDialog();
        }}
      >
        <DialogContent className="record-dialog access-dialog">
          <div className="access-dialog-header">
            <DialogTitle>Restablecer clave</DialogTitle>
            <DialogDescription>
              Esta acción cerrará todas las sesiones activas de la cuenta y exigirá un cambio de
              contraseña en el próximo ingreso.
            </DialogDescription>
          </div>

          <form className="access-dialog-form" onSubmit={restorePassword} noValidate>
            <div className="access-dialog-body">
              {reset && (
                <div className="access-dialog-context">
                  <span
                    className={
                      'access-avatar' +
                      (!reset.active ? ' is-inactive' : reset.admin ? ' is-admin' : '')
                    }
                    aria-hidden="true"
                  >
                    {initialsFor(reset.display)}
                  </span>
                  <div>
                    <strong>{displayName(reset.display)}</strong>
                    <small>
                      Usuario <code className="access-username">{reset.username}</code>
                    </small>
                  </div>
                </div>
              )}

              {dialogError && (
                <div className="access-error" role="alert">
                  <AlertCircle size={18} aria-hidden="true" />
                  <div>
                    <strong>No se pudo restablecer la clave</strong>
                    <p>{dialogError}</p>
                  </div>
                </div>
              )}

              <div className="access-field">
                <label htmlFor={resetPassId}>Nueva contraseña inicial</label>
                <p id={resetPassHintId} className="access-field-hint">
                  Entre 12 y 200 caracteres, sin incluir el usuario. Compártela por un canal
                  privado.
                </p>
                <PasswordInput
                  id={resetPassId}
                  name="resetPassword"
                  autoComplete="new-password"
                  disabled={busy}
                  value={password}
                  invalid={!!fieldErrors.resetPassword}
                  describedBy={
                    fieldErrors.resetPassword
                      ? `${resetPassHintId} ${resetPassErrId}`
                      : resetPassHintId
                  }
                  onChange={(val) => {
                    setPassword(val);
                    if (reset && !validatePasswordPolicy(val, reset.username)) {
                      clearFieldError('resetPassword');
                    }
                  }}
                  onBlur={() => {
                    if (reset && password.length > 0) {
                      const err = validatePasswordPolicy(password, reset.username);
                      if (err) setFieldErrors((prev) => ({ ...prev, resetPassword: err }));
                    }
                  }}
                />
                {fieldErrors.resetPassword && (
                  <p id={resetPassErrId} className="access-field-error">
                    {fieldErrors.resetPassword}
                  </p>
                )}
              </div>
            </div>

            <div className="access-dialog-footer">
              <Button type="button" variant="outline" disabled={busy} onClick={closeResetDialog}>
                Cancelar
              </Button>
              <Button disabled={busy} type="submit">
                {busy ? <LoaderCircle size={16} className="spin" aria-hidden="true" /> : null}
                {busy ? 'Guardando…' : 'Restablecer contraseña'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
