import {
  Children,
  isValidElement,
  useId,
  useRef,
  useState,
  type ReactNode,
  type SelectHTMLAttributes,
} from 'react';
import { Popover } from 'radix-ui';
import { Check, ChevronDown, Search } from 'lucide-react';
import { Input } from '@/components/ui/input';

// Conserva los valores, eventos de cambio y nombres de los controles existentes.
export default function Select({
  children,
  value,
  onChange,
  id,
  disabled,
  className,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement>) {
  const generated = useId(),
    listId = generated + '-list',
    native = useRef<HTMLSelectElement>(null),
    search = useRef<HTMLInputElement>(null),
    content = useRef<HTMLDivElement>(null),
    list = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false),
    [query, setQuery] = useState(''),
    [active, setActive] = useState(0);
  function text(node: ReactNode): string {
    return Children.toArray(node)
      .map((child) =>
        isValidElement<{ children?: ReactNode }>(child)
          ? text(child.props.children)
          : String(child),
      )
      .join('');
  }
  const options = Children.toArray(children).flatMap((child) =>
    isValidElement<{ value?: string | number; children?: ReactNode; disabled?: boolean }>(child) &&
    child.type === 'option'
      ? [
          {
            value: String(child.props.value ?? text(child.props.children)),
            label: text(child.props.children),
            disabled: child.props.disabled,
          },
        ]
      : [],
  );
  const normalize = (s: string) =>
    s
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLocaleLowerCase('es');
  const matches = options.filter((option) => normalize(option.label).includes(normalize(query)));
  const selected = options.find((option) => option.value === String(value ?? ''));
  const searchable = options.length > 7;
  function choose(key: string) {
    if (native.current) {
      native.current.value = key;
      native.current.dispatchEvent(new Event('change', { bubbles: true }));
    }
    setOpen(false);
  }
  function move(next: number) {
    const index = Math.max(0, Math.min(matches.length - 1, next));
    setActive(index);
    document.getElementById(listId + '-' + index)?.scrollIntoView({ block: 'nearest' });
  }
  return (
    <>
      <select
        {...props}
        id={undefined}
        aria-hidden="true"
        tabIndex={-1}
        style={{ display: 'none' }}
        ref={native}
        value={value}
        onChange={onChange}
        disabled={disabled}
      >
        {children}
      </select>
      <Popover.Root
        open={open}
        onOpenChange={(v) => {
          setOpen(v);
          if (v) {
            setQuery('');
            setActive(
              Math.max(
                0,
                options.findIndex((o) => o.value === String(value ?? '')),
              ),
            );
          }
        }}
      >
        <Popover.Trigger asChild>
          <button
            id={id ?? generated}
            type="button"
            className={'select-trigger ' + (className ?? '')}
            role="combobox"
            aria-label={props['aria-label']}
            aria-expanded={open}
            aria-haspopup="listbox"
            aria-controls={open ? listId : undefined}
            aria-required={props.required || props['aria-required']}
            aria-invalid={props['aria-invalid']}
            aria-describedby={props['aria-describedby']}
            disabled={disabled}
            onBlur={props.onBlur as unknown as React.FocusEventHandler<HTMLButtonElement>}
            onKeyDown={(e) => {
              if (['ArrowDown', 'ArrowUp'].includes(e.key)) {
                e.preventDefault();
                setOpen(true);
              }
            }}
          >
            <span>{selected?.label ?? 'Seleccionar una opción'}</span>
            <ChevronDown size={16} />
          </button>
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content
            role="presentation"
            ref={content}
            className="select-popover"
            align="start"
            sideOffset={6}
            collisionPadding={12}
            tabIndex={-1}
            onOpenAutoFocus={(e) => {
              e.preventDefault();
              (searchable ? search.current : list.current)?.focus();
            }}
            onKeyDown={(e) => {
              if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();
                move(active + (e.key === 'ArrowDown' ? 1 : -1));
              } else if (e.key === 'Enter' || (!searchable && e.key === ' ')) {
                e.preventDefault();
                const option = matches[active];
                if (option && !option.disabled) choose(option.value);
              } else if (e.key === 'Home' && !searchable) {
                e.preventDefault();
                move(0);
              } else if (e.key === 'End' && !searchable) {
                e.preventDefault();
                move(matches.length - 1);
              } else if (!searchable && e.key.length === 1) {
                const found = matches.findIndex((o) =>
                  normalize(o.label).startsWith(normalize(e.key)),
                );
                if (found >= 0) move(found);
              }
            }}
          >
            {searchable && (
              <div className="reference-search">
                <Search size={16} />
                <Input
                  ref={search}
                  aria-label="Buscar opciones"
                  role="combobox"
                  aria-expanded="true"
                  aria-autocomplete="list"
                  aria-controls={listId}
                  aria-activedescendant={matches[active] ? listId + '-' + active : undefined}
                  placeholder="Escribe para buscar…"
                  autoComplete="off"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setActive(0);
                  }}
                />
              </div>
            )}
            <div
              ref={list}
              tabIndex={-1}
              className="select-options"
              role="listbox"
              id={listId}
              aria-label={props['aria-label'] ?? 'Opciones'}
              aria-activedescendant={matches[active] ? listId + '-' + active : undefined}
            >
              {matches.map((option, index) => (
                <button
                  id={listId + '-' + index}
                  type="button"
                  role="option"
                  aria-selected={option.value === String(value ?? '')}
                  tabIndex={-1}
                  data-active={index === active}
                  disabled={option.disabled}
                  key={option.value}
                  onMouseDown={(e) => e.preventDefault()}
                  onMouseEnter={() => setActive(index)}
                  onClick={() => choose(option.value)}
                >
                  <span>{option.label}</span>
                  {option.value === String(value ?? '') && <Check size={16} />}
                </button>
              ))}
              {!matches.length && (
                <p className="reference-message" role="status">
                  No encontramos coincidencias.
                </p>
              )}
            </div>
            <div className="reference-help">
              ↑ ↓ para recorrer · Enter para seleccionar · Esc para cerrar
            </div>
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>
    </>
  );
}
