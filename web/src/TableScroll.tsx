import type { ReactNode } from 'react';
import { MoveHorizontal } from 'lucide-react';
export default function TableScroll({ children }: { children: ReactNode }) {
  return (
    <>
      <p className="table-scroll-hint">
        <MoveHorizontal size={18} />
        Desliza la tabla para ver todas las columnas. También puedes enfocarla y usar las flechas.
      </p>
      <div
        className="table-scroll"
        tabIndex={0}
        role="region"
        aria-label="Tabla de datos con desplazamiento horizontal"
      >
        {children}
      </div>
    </>
  );
}
