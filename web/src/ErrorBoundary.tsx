import React from 'react';

type State = { hasError: boolean };

export default class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error) {
    console.error('Error inesperado en la interfaz:', error);
  }

  render() {
    if (!this.state.hasError) return this.props.children;
    return (
      <main className="error-boundary-shell" role="alert">
        <section className="error-boundary-card">
          <h1>Ocurrió un problema inesperado</h1>
          <p>
            La pantalla encontró un error al mostrar esta vista. Puedes volver al inicio o recargar
            la aplicación para continuar.
          </p>
          <div className="error-boundary-actions">
            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                window.location.hash = '#/';
                this.setState({ hasError: false });
              }}
            >
              Volver al inicio
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => window.location.reload()}
            >
              Recargar aplicación
            </button>
          </div>
        </section>
      </main>
    );
  }
}
