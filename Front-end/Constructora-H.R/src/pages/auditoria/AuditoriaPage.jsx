import { useState, useEffect } from 'react';
import { auditoriaService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';

export function AuditoriaPage() {
  const { esAdmin } = useAuth();
  const [registros, setRegistros] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [filtroEntidad, setFiltroEntidad] = useState('');
  const [filtroAccion, setFiltroAccion] = useState('');

  const cargarAuditoria = async () => {
    if (!esAdmin) return;
    setLoading(true);
    setError(null);
    try {
      const params = {};
      if (filtroEntidad) params.entidad = filtroEntidad;
      if (filtroAccion) params.accion = filtroAccion;
      const data = await auditoriaService.getAll(params);
      setRegistros(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Error al consultar la bitácora de auditoría.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (esAdmin) {
      cargarAuditoria();
    }
  }, [filtroEntidad, filtroAccion, esAdmin]);

  // Verificación estricta de RBAC: Módulo exclusivo para Administrador y Jefe
  if (!esAdmin) {
    return (
      <div style={{ padding: '40px 20px', textAlign: 'center' }}>
        <div
          className="cad-panel"
          style={{
            maxWidth: '560px',
            margin: '0 auto',
            padding: '32px',
            borderLeft: '4px solid #b91c1c',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '12px' }}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <h2 style={{ fontSize: '18px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
              ACCESO DENEGADO (HTTP 403)
            </h2>
          </div>
          <p style={{ fontSize: '13px', color: '#475569', lineHeight: 1.5 }}>
            La bitácora de auditoría forense del sistema es un recurso exclusivo para la Dirección Administrativa y de Seguridad. Su perfil actual no dispone de permisos para consultar el registro de eventos.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* BARRA SUPERIOR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            SEGURIDAD / TRAZABILIDAD & AUDITORÍA FORENSE
          </div>
          <h1 className="cad-page-title">BITÁCORA DE AUDITORÍA TRANSACCIONAL</h1>
          <p className="cad-page-subtitle">
            Registro inmutable de acciones, mutaciones y eventos de seguridad ejecutados en el sistema.
          </p>
        </div>

        <button
          type="button"
          className="cad-btn cad-btn-secondary"
          onClick={cargarAuditoria}
          style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 4 23 10 17 10" />
            <polyline points="1 20 1 14 7 14" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
          </svg>
          <span>Refrescar Registro</span>
        </button>
      </div>

      {/* FILTROS DE AUDITORÍA */}
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '16px', alignItems: 'center' }}>
        <input
          type="text"
          placeholder="Filtrar por entidad (ej: presupuesto, proyecto)..."
          value={filtroEntidad}
          onChange={(e) => setFiltroEntidad(e.target.value)}
          style={{
            padding: '7px 12px',
            borderRadius: '4px',
            border: '1px solid #cbd5e1',
            fontSize: '12.5px',
            width: '260px',
            maxWidth: '100%',
          }}
        />

        <input
          type="text"
          placeholder="Filtrar por acción (ej: CREAR, EDITAR, APROBAR)..."
          value={filtroAccion}
          onChange={(e) => setFiltroAccion(e.target.value)}
          style={{
            padding: '7px 12px',
            borderRadius: '4px',
            border: '1px solid #cbd5e1',
            fontSize: '12.5px',
            width: '260px',
            maxWidth: '100%',
          }}
        />

        <span style={{ fontSize: '12px', color: '#64748b' }}>
          {registros.length} eventos recuperados
        </span>
      </div>

      {error && (
        <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '12px 16px', borderRadius: '6px', marginBottom: '16px', fontSize: '13px' }}>
          {error}
        </div>
      )}

      {/* TABLA DE AUDITORÍA */}
      <div className="cad-panel" style={{ padding: 0, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            Consultando registros de auditoría forense...
          </div>
        ) : registros.length === 0 ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            No se hallaron registros de auditoría para los criterios seleccionados.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="cad-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left' }}>
                  <th style={{ padding: '10px 14px', width: '50px' }}>#ID</th>
                  <th style={{ padding: '10px 14px', width: '130px' }}>Fecha / Hora</th>
                  <th style={{ padding: '10px 14px', width: '140px' }}>Usuario</th>
                  <th style={{ padding: '10px 14px', width: '90px' }}>Acción</th>
                  <th style={{ padding: '10px 14px', width: '110px' }}>Entidad</th>
                  <th style={{ padding: '10px 14px', width: '70px' }}>ID Ref</th>
                  <th style={{ padding: '10px 14px' }}>Descripción del Evento</th>
                </tr>
              </thead>
              <tbody>
                {registros.map((r) => {
                  const accionUpper = (r.accion || '').toUpperCase();
                  const esAprobacion = accionUpper.includes('APROB') || accionUpper.includes('CREAR');
                  const esEliminacion = accionUpper.includes('ELIM') || accionUpper.includes('RECHAZ');
                  return (
                    <tr key={r.id_auditoria} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '10px 14px', fontFamily: 'monospace', fontWeight: 700, color: '#64748b' }}>
                        #{r.id_auditoria}
                      </td>
                      <td style={{ padding: '10px 14px', color: '#64748b', fontSize: '11.5px', whiteSpace: 'nowrap' }}>
                        {r.fecha ? r.fecha.replace('T', ' ').substring(0, 19) : 'N/D'}
                      </td>
                      <td style={{ padding: '10px 14px', fontWeight: 600, color: '#0f172a' }}>
                        {r.usuario || `ID ${r.id_usuario}`}
                      </td>
                      <td style={{ padding: '10px 14px' }}>
                        <span
                          style={{
                            background: esAprobacion ? '#ecfdf5' : esEliminacion ? '#fee2e2' : '#f1f5f9',
                            color: esAprobacion ? '#166534' : esEliminacion ? '#b91c1c' : '#475569',
                            padding: '2px 6px',
                            borderRadius: '4px',
                            fontSize: '10.5px',
                            fontWeight: 700,
                            fontFamily: 'monospace',
                          }}
                        >
                          {r.accion}
                        </span>
                      </td>
                      <td style={{ padding: '10px 14px', color: '#334155', fontWeight: 600 }}>
                        {r.entidad}
                      </td>
                      <td style={{ padding: '10px 14px', fontFamily: 'monospace', color: '#64748b' }}>
                        {r.id_entidad ?? '-'}
                      </td>
                      <td style={{ padding: '10px 14px', color: '#334155', lineHeight: 1.45 }}>
                        {r.descripcion}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default AuditoriaPage;
