import TableScroll from './TableScroll';
import Select from './Select';
import { useEffect, useState, type FormEvent } from 'react';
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
export function PasswordForm({ user, onComplete }: { user: Session; onComplete: () => void }) {
  const [current, setCurrent] = useState(''),
    [password, setPassword] = useState(''),
    [repeat, setRepeat] = useState(''),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('');
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');
    if (password !== repeat) {
      setError('Las contraseñas nuevas no coinciden.');
      return;
    }
    setBusy(true);
    try {
      await api('/auth/password', { method: 'POST', body: send({ current, password }) });
      onComplete();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel operation-card">
      <h2>{user.must_change ? 'Cambia tu contraseña inicial' : 'Cambiar contraseña'}</h2>
      <p>
        {displayName(user.display)} · {user.username}
      </p>
      <p>
        Usa al menos 12 caracteres. Al guardar se cerrarán todas tus sesiones; inicia sesión con la
        clave nueva.
      </p>
      <form className="operation-form" onSubmit={submit}>
        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}
        <label>
          Contraseña actual
          <Input
            type="password"
            autoComplete="current-password"
            required
            maxLength={200}
            value={current}
            onChange={(e) => setCurrent(e.target.value)}
          />
        </label>
        <label>
          Nueva contraseña
          <Input
            type="password"
            autoComplete="new-password"
            required
            minLength={12}
            maxLength={200}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        <label>
          Repite la nueva contraseña
          <Input
            type="password"
            autoComplete="new-password"
            required
            minLength={12}
            maxLength={200}
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
          />
        </label>
        <Button disabled={busy} type="submit">
          {busy ? 'Guardando…' : 'Guardar contraseña y cerrar sesiones'}
        </Button>
      </form>
    </section>
  );
}

export default function Access() {
  const [rows, setRows] = useState<User[]>([]),
    [error, setError] = useState(''),
    [notice, setNotice] = useState(''),
    [busy, setBusy] = useState(false),
    [editing, setEditing] = useState<User | null>(),
    [reset, setReset] = useState<User>(),
    [password, setPassword] = useState('');
  const [username, setUsername] = useState(''),
    [display, setDisplay] = useState(''),
    [role, setRole] = useState<'operator' | 'reader'>('reader'),
    [admin, setAdmin] = useState(false),
    [active, setActive] = useState(true);
  async function load() {
    try {
      setRows((await api<{ rows: User[] }>('/users')).rows);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  function open(user: User | null) {
    setEditing(user);
    setUsername(user?.username ?? '');
    setDisplay(user?.display ?? '');
    setRole(user?.role ?? 'reader');
    setAdmin(user?.admin ?? false);
    setActive(user?.active ?? true);
    setPassword('');
    setError('');
    setNotice('');
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      if (editing)
        await api('/users/' + editing.username, {
          method: 'PUT',
          body: send({ display, role, admin, active }),
        });
      else
        await api('/users', {
          method: 'POST',
          body: send({ username, display, role, admin, password }),
        });
      setEditing(undefined);
      setPassword('');
      setNotice(
        editing
          ? 'Cuenta actualizada; sus sesiones fueron revocadas.'
          : 'Cuenta creada. Comparte la clave inicial de forma privada; deberá cambiarla al ingresar.',
      );
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function restore(e: FormEvent) {
    e.preventDefault();
    if (!reset) return;
    setBusy(true);
    setError('');
    try {
      await api('/users/' + reset.username + '/password', {
        method: 'POST',
        body: send({ password }),
      });
      setReset(undefined);
      setPassword('');
      setNotice(
        'Clave restablecida; sesiones revocadas y cambio obligatorio en el próximo ingreso.',
      );
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">ADMINISTRACIÓN</span>
          <h1>Usuarios y accesos</h1>
          <p>Una cuenta por persona para identificar los cambios realizados.</p>
        </div>
        <Button onClick={() => open(null)}>Crear usuario</Button>
      </div>
      {notice && (
        <p className="success-note" role="status">
          {notice}
        </p>
      )}
      {error && editing === undefined && !reset && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}
      <section className="panel">
        <TableScroll>
          <table className="records-table">
            <thead>
              <tr>
                <th>Persona y usuario</th>
                <th>Permisos</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.username}>
                  <td>
                    <strong>{displayName(u.display)}</strong>
                    <br />
                    <small>{u.username}</small>
                  </td>
                  <td>
                    {u.role === 'operator' ? 'Operador' : 'Consulta'}
                    {u.admin ? ' · Administra accesos' : ''}
                  </td>
                  <td>
                    {u.active ? 'Activa' : 'Desactivada'}
                    {u.must_change ? ' · Cambio de clave pendiente' : ''}
                  </td>
                  <td>
                    <Button variant="outline" size="sm" onClick={() => open(u)}>
                      Editar
                    </Button>{' '}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setReset(u);
                        setPassword('');
                        setError('');
                      }}
                    >
                      Restablecer clave
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
      </section>
      <p className="list-note">
        Los nombres de usuario se conservan en el historial. Las cuentas se desactivan; no se
        eliminan. Los cambios de permisos cierran sus sesiones.
      </p>
      <Dialog
        open={editing !== undefined}
        onOpenChange={(v) => {
          if (!v && !busy) setEditing(undefined);
        }}
      >
        <DialogContent>
          <DialogTitle>{editing ? 'Editar cuenta' : 'Crear cuenta individual'}</DialogTitle>
          <DialogDescription>Asigna permisos según las tareas de la persona.</DialogDescription>
          <form className="operation-form" onSubmit={submit}>
            {error && (
              <p className="error-banner" role="alert">
                {error}
              </p>
            )}
            <label>
              Usuario
              <Input
                value={username}
                disabled={!!editing || busy}
                required
                pattern="[a-z][a-z0-9._-]{2,59}"
                maxLength={60}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="nombre.apellido"
              />
            </label>
            <label>
              Nombre de la persona
              <Input
                value={editing && editing.display === display ? displayName(display) : display}
                disabled={busy}
                required
                minLength={2}
                maxLength={120}
                onChange={(e) => setDisplay(e.target.value)}
              />
            </label>
            <label>
              Permisos
              <Select
                aria-label="Permisos"
                value={role}
                disabled={busy}
                onChange={(e) => setRole(e.target.value as 'operator' | 'reader')}
              >
                <option value="reader">Consulta</option>
                <option value="operator">Operador</option>
              </Select>
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={admin}
                disabled={busy}
                onChange={(e) => setAdmin(e.target.checked)}
              />
              Administrar accesos y consistencia
            </label>
            {editing ? (
              <label className="check-label">
                <input
                  type="checkbox"
                  checked={active}
                  disabled={busy}
                  onChange={(e) => setActive(e.target.checked)}
                />
                Cuenta activa
              </label>
            ) : (
              <label>
                Contraseña inicial
                <Input
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={12}
                  maxLength={200}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
            )}
            <Button disabled={busy} type="submit">
              {busy ? 'Guardando…' : 'Guardar cuenta'}
            </Button>
          </form>
        </DialogContent>
      </Dialog>
      <Dialog
        open={!!reset}
        onOpenChange={(v) => {
          if (!v && !busy) setReset(undefined);
        }}
      >
        <DialogContent>
          <DialogTitle>Restablecer clave de {reset?.username}</DialogTitle>
          <DialogDescription>
            Esta acción cerrará todas las sesiones de la cuenta.
          </DialogDescription>
          <form className="operation-form" onSubmit={restore}>
            {error && (
              <p role="alert" className="error-banner">
                {error}
              </p>
            )}
            <label>
              Nueva contraseña inicial
              <Input
                type="password"
                autoComplete="new-password"
                required
                minLength={12}
                maxLength={200}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <Button disabled={busy}>Restablecer contraseña</Button>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
