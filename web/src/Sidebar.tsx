import { useEffect, useState } from 'react';
import {
  Activity,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  CreditCard,
  Database,
  FolderOpen,
  LayoutDashboard,
  Monitor,
  PanelLeftClose,
  PanelLeftOpen,
  Radio,
  ShieldCheck,
  Signal,
  Users,
} from 'lucide-react';
import type { Meta, Session } from './api';

type Props = {
  meta: Meta;
  user: Session;
  path: string;
  go: (path: string) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
};
const icons: Record<string, typeof Users> = {
  'Clientes y servicios': Users,
  'Pagos y atención': CreditCard,
  Infraestructura: Radio,
  Monitoreo: Activity,
};
export default function Sidebar({ meta, user, path, go, collapsed, onToggleCollapse }: Props) {
  const route = path.split('?')[0];
  const activeGroup = Object.entries(meta.groups).find(([, names]) =>
    names.some((name) => route === '/module/' + name),
  )?.[0];
  const [opened, setOpened] = useState<string | null>(activeGroup ?? null);
  useEffect(() => {
    if (activeGroup) setOpened(activeGroup);
  }, [activeGroup]);
  function link(target: string, label: string, Icon: typeof Users) {
    const current = route === target || (target === '/audit' && route.startsWith('/audit'));
    return (
      <button
        type="button"
        className={'sidebar-link' + (current ? ' is-current' : '')}
        aria-current={current ? 'page' : undefined}
        aria-label={label}
        title={collapsed ? label : undefined}
        onClick={() => go(target)}
      >
        <Icon size={19} />
        <span className="sidebar-link-label">{label}</span>
        {current && <span className="sidebar-current-dot" aria-hidden="true" />}
      </button>
    );
  }
  const initials = user.display
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
    .toUpperCase();
  return (
    <>
      <header className="sidebar-header">
        <button
          className="sidebar-brand"
          aria-label="Telecom: volver al resumen"
          onClick={() => go('/dashboard')}
        >
          <span className="sidebar-brand-symbol">
            <Signal size={24} />
          </span>
          <span className="sidebar-brand-name">
            telecom<span>.</span>
          </span>
        </button>
        <button
          type="button"
          className="sidebar-collapse"
          aria-label={collapsed ? 'Expandir barra lateral' : 'Contraer barra lateral'}
          aria-expanded={!collapsed}
          onClick={onToggleCollapse}
          title={collapsed ? 'Expandir barra lateral' : 'Contraer barra lateral'}
        >
          {collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
        </button>
      </header>
      <nav className="sidebar-navigation" aria-label="Navegación principal">
        <div className="sidebar-overview">
          {link('/dashboard', 'Resumen general', LayoutDashboard)}
        </div>
        <section className="sidebar-section" aria-label="Gestión">
          <h2 className="sidebar-section-title">Gestión</h2>
          {Object.entries(meta.groups).map(([group, names], index) => {
            const Icon = icons[group] ?? Activity,
              isOpen = opened === group,
              panel = 'sidebar-group-' + index;
            return (
              <div className="sidebar-group" key={group}>
                <button
                  type="button"
                  className={
                    'sidebar-link sidebar-group-trigger' +
                    (activeGroup === group ? ' contains-current' : '')
                  }
                  aria-label={group}
                  title={collapsed ? group : undefined}
                  aria-expanded={isOpen && !collapsed}
                  aria-controls={panel}
                  onClick={() => {
                    if (collapsed) {
                      onToggleCollapse();
                      setOpened(group);
                    } else setOpened(isOpen ? null : group);
                  }}
                >
                  <Icon size={19} />
                  <span className="sidebar-link-label">{group}</span>
                  <ChevronDown
                    size={15}
                    className={'sidebar-group-chevron' + (isOpen ? ' rotated' : '')}
                  />
                </button>
                <div id={panel} className="sidebar-submenu" hidden={!isOpen || collapsed}>
                  {names.map((name) => (
                    <button
                      type="button"
                      key={name}
                      className={
                        'sidebar-sub-link' + (route === '/module/' + name ? ' is-current' : '')
                      }
                      aria-current={route === '/module/' + name ? 'page' : undefined}
                      onClick={() => go('/module/' + name)}
                    >
                      <span>{meta.entities[name].label}</span>
                      {route === '/module/' + name && (
                        <span className="sidebar-current-dot" aria-hidden="true" />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </section>
        <section className="sidebar-section" aria-label="Consultas">
          <h2 className="sidebar-section-title">Consultas</h2>
          {link('/dossier', 'Expediente de línea', FolderOpen)}
          {link('/reports', 'Reportes', ClipboardList)}
          {link('/audit', 'Historial de cambios', ShieldCheck)}
        </section>
        <section className="sidebar-section" aria-label="Control">
          <h2 className="sidebar-section-title">Control</h2>
          {link('/integrity', 'Consistencia de datos', Database)}
          {link('/performance', 'Rendimiento', Activity)}
          {user.admin && link('/users', 'Usuarios y accesos', Users)}
        </section>
        <section className="sidebar-section sidebar-project" aria-label="Proyecto">
          <h2 className="sidebar-section-title">Proyecto</h2>
          {link('/compare', 'Comparar versiones', Monitor)}
        </section>
      </nav>
      <footer className="sidebar-footer">
        <button
          className={'sidebar-account' + (route === '/account' ? ' is-current' : '')}
          aria-label={collapsed ? user.display + ' · Mi cuenta' : undefined}
          aria-current={route === '/account' ? 'page' : undefined}
          title={collapsed ? 'Mi cuenta · ' + user.display : undefined}
          onClick={() => go('/account')}
        >
          <span className="sidebar-account-avatar" aria-hidden="true">
            {initials}
          </span>
          <span className="sidebar-account-details">
            <strong title={user.display}>{user.display}</strong>
            <span>
              {user.role === 'operator' ? 'Operador' : 'Solo consulta'}
              {user.admin ? ' · Administración' : ''}
            </span>
          </span>
          <span className="sr-only">Mi cuenta</span>
          <ChevronRight size={17} className="sidebar-account-arrow" />
        </button>
      </footer>
    </>
  );
}
