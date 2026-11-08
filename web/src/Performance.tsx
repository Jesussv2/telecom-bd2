import TableScroll from './TableScroll';
import { useEffect, useState } from 'react';
import { api } from './api';
type Measurement = {
  usuarios_simultaneos: number;
  peticiones: number;
  errores: number;
  p50_ms: number;
  p95_ms: number;
  max_ms: number;
  peticiones_por_segundo: number;
};
type Result = {
  fecha_utc: string;
  actual: Measurement[];
  ampliado: Measurement[];
  datos_ampliados: { clientes_oracle: number; consumos_mongodb: number };
  origen_sin_cambios: boolean;
  objetivo_cumplido: boolean;
  alcance: string;
};
export default function Performance() {
  const [data, setData] = useState<Result>(),
    [error, setError] = useState('');
  useEffect(() => {
    api<Result>('/performance')
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);
  if (error)
    return (
      <p className="error-banner" role="alert">
        {error}
      </p>
    );
  if (!data) return <p role="status">Cargando medición…</p>;
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">MEDICIÓN LOCAL</span>
          <h1>Rendimiento de consultas</h1>
          <p>{new Date(data.fecha_utc).toLocaleString('es-PE', { timeZone: 'America/Lima' })}</p>
        </div>
      </div>
      <section className="panel operation-card">
        <h2>{data.objetivo_cumplido ? 'Objetivo local cumplido' : 'Resultado para revisión'}</h2>
        <p>
          Objetivo de esta prueba: cero errores y percentil 95 inferior a 1000 ms. El percentil 95
          indica el tiempo que no superó el 95 % de las peticiones medidas.
        </p>
        <p>{data.alcance}</p>
      </section>
      {[
        ['actual', 'Datos actuales · HTTP real'],
        [
          'ampliado',
          `${data.datos_ampliados.clientes_oracle.toLocaleString('es-PE')} clientes y ${data.datos_ampliados.consumos_mongodb.toLocaleString('es-PE')} consumos · API en proceso`,
        ],
      ].map(([key, title]) => (
        <section className="panel operation-card" key={key}>
          <h2>{title}</h2>
          <TableScroll>
            <table className="records-table">
              <thead>
                <tr>
                  <th>Usuarios</th>
                  <th>Peticiones</th>
                  <th>Errores</th>
                  <th>Mediana</th>
                  <th>Percentil 95</th>
                  <th>Máximo</th>
                  <th>Peticiones/s</th>
                </tr>
              </thead>
              <tbody>
                {data[key as 'actual' | 'ampliado'].map((r) => (
                  <tr key={r.usuarios_simultaneos}>
                    <td>{r.usuarios_simultaneos}</td>
                    <td>{r.peticiones}</td>
                    <td>{r.errores}</td>
                    <td>{r.p50_ms} ms</td>
                    <td>
                      <strong>{r.p95_ms} ms</strong>
                    </td>
                    <td>{r.max_ms} ms</td>
                    <td>{r.peticiones_por_segundo}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        </section>
      ))}
      <section className="panel operation-card">
        <h2>Cómo interpretar los resultados</h2>
        <p>
          Los transportes y los volúmenes son diferentes: las dos series no son una comparación
          directa de velocidad. La prueba ampliada usa destinos aislados que se retiran al terminar.
        </p>
        <p>
          {data.origen_sin_cambios
            ? 'Los datos y la auditoría de negocio del origen permanecieron sin cambios durante la medición.'
            : 'El origen cambió durante la medición.'}{' '}
          Son resultados de este equipo y esta carga; no representan la capacidad de una instalación
          de producción.
        </p>
      </section>
    </>
  );
}
