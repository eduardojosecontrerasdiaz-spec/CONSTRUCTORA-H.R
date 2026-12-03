import React from 'react';

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('CAD ErrorBoundary capturó un error:', error, errorInfo);
  }

  handleReload = () => {
    this.setState({ hasError: false, error: null });
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '40px', maxWidth: '700px', margin: '40px auto' }}>
          <div className="cad-panel" style={{ padding: '32px', textAlign: 'center', border: '1px solid #fecaca' }}>
            <div
              style={{
                width: '56px',
                height: '56px',
                borderRadius: '50%',
                background: '#fee2e2',
                color: '#b91c1c',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                margin: '0 auto 16px',
              }}
            >
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            </div>
            <h2 style={{ fontSize: '18px', fontWeight: 800, color: '#0f172a', margin: '0 0 8px' }}>
              Diagnóstico de Módulo CAD
            </h2>
            <p style={{ fontSize: '13px', color: '#64748b', margin: '0 0 20px', lineHeight: 1.5 }}>
              Ocurrió una excepción inesperada al renderizar la vista. Puedes recargar el componente o regresar al Dashboard.
            </p>
            {this.state.error && (
              <pre
                style={{
                  textAlign: 'left',
                  background: '#f8fafc',
                  padding: '12px 16px',
                  borderRadius: '6px',
                  border: '1px solid #e2e8f0',
                  fontSize: '11.5px',
                  color: '#b91c1c',
                  overflowX: 'auto',
                  marginBottom: '24px',
                  fontFamily: 'monospace',
                }}
              >
                {this.state.error.toString()}
              </pre>
            )}
            <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
              <button
                type="button"
                onClick={this.handleReload}
                className="cad-btn-primary"
                style={{ padding: '8px 20px' }}
              >
                Recargar Módulo
              </button>
              <button
                type="button"
                onClick={() => (window.location.href = '/dashboard')}
                className="cad-btn-outline"
                style={{ padding: '8px 20px' }}
              >
                Ir al Dashboard
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
