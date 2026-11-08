import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  AlertCircle,
  ArrowRight,
  ClipboardList,
  Eye,
  EyeOff,
  LoaderCircle,
  Radio,
  Signal,
  Users,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api, send, useToken, type Session } from './api';

export default function Login({
  onLogin,
  notice,
}: {
  onLogin: (session: Session) => void;
  notice?: string;
}) {
  const [username, setUsername] = useState(''),
    [password, setPassword] = useState('');
  const [visible, setVisible] = useState(false),
    [pending, setPending] = useState(false),
    [error, setError] = useState('');
  const errorBox = useRef<HTMLDivElement>(null),
    submitting = useRef(false);
  useEffect(() => {
    if (error) errorBox.current?.focus();
  }, [error]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setError('');
    try {
      const session = await api<Session>('/auth/login', {
        method: 'POST',
        body: send({ username, password }),
      });
      useToken(session.csrf);
      onLogin(session);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'No se pudo iniciar sesión. Vuelve a intentarlo.',
      );
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }
  return (
    <div className="auth-page">
      <section className="auth-access" aria-labelledby="auth-title">
        <header className="auth-header">
          <div className="auth-brand">
            <span className="auth-brand-symbol">
              <Signal size={24} aria-hidden="true" />
            </span>
            <span>
              telecom<span className="auth-brand-period">.</span>
            </span>
          </div>
        </header>
        <div className="auth-form-area">
          <form
            className="auth-form"
            onSubmit={submit}
            aria-labelledby="auth-title"
            aria-describedby={error ? 'auth-error' : 'auth-intro'}
            aria-busy={pending}
          >
            <h1 id="auth-title">Inicia sesión</h1>
            {notice && (
              <p className="auth-session-note" role="status">
                {notice}
              </p>
            )}
            <p id="auth-intro" className="auth-intro">
              Tu espacio para gestionar servicios, red y atención.
            </p>
            {error && (
              <div id="auth-error" ref={errorBox} className="auth-error" role="alert" tabIndex={-1}>
                <AlertCircle size={20} aria-hidden="true" />
                <div>
                  <strong>No pudimos iniciar sesión</strong>
                  <p>{error}</p>
                </div>
              </div>
            )}
            <div className="auth-field">
              <label htmlFor="username">Usuario</label>
              <Input
                id="username"
                name="username"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                required
                disabled={pending}
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="Ingresa tu usuario"
              />
            </div>
            <div className="auth-field">
              <label htmlFor="password">Contraseña</label>
              <div className="auth-password">
                <Input
                  id="password"
                  name="password"
                  type={visible ? 'text' : 'password'}
                  autoComplete="current-password"
                  required
                  disabled={pending}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Ingresa tu contraseña"
                />
                <button
                  type="button"
                  className="auth-password-toggle"
                  disabled={pending}
                  aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  aria-pressed={visible}
                  aria-controls="password"
                  onClick={() => setVisible((value) => !value)}
                >
                  {visible ? (
                    <EyeOff size={20} aria-hidden="true" />
                  ) : (
                    <Eye size={20} aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>
            <Button className="auth-submit" type="submit" disabled={pending}>
              {pending ? (
                <>
                  <LoaderCircle size={19} className="spin" aria-hidden="true" />
                  Ingresando…
                </>
              ) : (
                <>
                  Entrar al panel
                  <ArrowRight size={19} aria-hidden="true" />
                </>
              )}
            </Button>
            <div className="auth-help">
              <h2>¿Necesitas acceso?</h2>
              <p>Solicita tu usuario o ayuda con tu contraseña al administrador del proyecto.</p>
            </div>
          </form>
        </div>
        <footer className="auth-access-footer">Telecom · Proyecto de Base de Datos II</footer>
      </section>
      <aside className="auth-context" aria-labelledby="auth-context-title">
        <div className="auth-context-content">
          <h2 id="auth-context-title">
            Toda tu operación,
            <br />
            conectada.
          </h2>
          <p className="auth-context-intro">
            La información comercial y el historial técnico, en un mismo lugar.
          </p>
          <ul className="auth-capabilities">
            <li>
              <Users size={23} aria-hidden="true" />
              <div>
                <h3>Clientes y servicios</h3>
                <p>Planes, contratos y líneas de servicio.</p>
              </div>
            </li>
            <li>
              <Radio size={23} aria-hidden="true" />
              <div>
                <h3>Infraestructura de red</h3>
                <p>Estaciones base, antenas y equipos.</p>
              </div>
            </li>
            <li>
              <ClipboardList size={23} aria-hidden="true" />
              <div>
                <h3>Atención y monitoreo</h3>
                <p>Solicitudes, incidencias y eventos de red.</p>
              </div>
            </li>
          </ul>
        </div>
      </aside>
    </div>
  );
}
