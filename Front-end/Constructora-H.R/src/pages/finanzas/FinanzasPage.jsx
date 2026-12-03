import { useState, useEffect } from 'react';
import { ingresosService, egresosService, proyectosService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export function FinanzasPage() {
  const { user, esAdmin, esIngeniero, esOperador } = useAuth();
  const { showToast } = useToast();

  const [activeTab, setActiveTab] = useState('ingresos'); // 'ingresos' | 'egresos'
  const [proyectos, setProyectos] = useState([]);
  const [selectedProyecto, setSelectedProyecto] = useState('');
  const [ingresos, setIngresos] = useState([]);
  const [egresos, setEgresos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [formMonto, setFormMonto] = useState('');
  const [formConcepto, setFormConcepto] = useState('');
  const [formProyectoId, setFormProyectoId] = useState('');

  const cargarDatos = async () => {
    if (esOperador) return;
    setLoading(true);
    setError(null);
    try {
      const [proyData, ingData, egData] = await Promise.all([
        proyectosService.getAll(),
        ingresosService.getAll(selectedProyecto || null),
        egresosService.getAll(selectedProyecto || null),
      ]);
      setProyectos(Array.isArray(proyData) ? proyData : []);
      setIngresos(Array.isArray(ingData) ? ingData : []);
      setEgresos(Array.isArray(egData) ? egData : []);
    } catch (err) {
      setError(err.message || 'Error al cargar registros financieros');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!esOperador) {
      cargarDatos();
    }
  }, [selectedProyecto, esOperador]);

  // Verificación de RBAC: Operadores bloqueados
  if (esOperador) {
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
            El módulo de movimientos financieros (Ingresos y Egresos) está restringido para la Dirección Administrativa y la Supervisión Técnica de Obras. Su cuenta actual con rol <strong>Operador</strong> no tiene autorización para consultar o gestionar finanzas.
          </p>
        </div>
      </div>
    );
  }

  const totalIngresos = ingresos.reduce((acc, curr) => acc + (Number(curr.monto) || 0), 0);
  const totalEgresos = egresos.reduce((acc, curr) => acc + (Number(curr.monto) || 0), 0);
  const balanceNeto = totalIngresos - totalEgresos;

  const handleOpenModal = () => {
    setFormMonto('');
    setFormConcepto('');
    setFormProyectoId(selectedProyecto || (proyectos[0]?.id_proyecto ? String(proyectos[0].id_proyecto) : ''));
    setIsModalOpen(true);
  };

  const handleRegistrar = async (e) => {
    e.preventDefault();
    if (!formProyectoId) {
      showToast('Seleccione un proyecto válido.', 'error');
      return;
    }
    if (!formConcepto.trim()) {
      showToast('El concepto del movimiento es obligatorio.', 'error');
      return;
    }
    const montoNum = parseFloat(formMonto);
    if (isNaN(montoNum) || montoNum <= 0) {
      showToast('Ingrese un monto numérico positivo.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        id_proyecto: parseInt(formProyectoId),
        concepto: formConcepto.trim(),
        monto: montoNum,
      };

      if (activeTab === 'ingresos') {
        await ingresosService.create(payload.id_proyecto, payload);
        showToast('Ingreso registrado exitosamente.', 'success');
      } else {
        await egresosService.create(payload.id_proyecto, payload);
        showToast('Egreso registrado exitosamente.', 'success');
      }

      setIsModalOpen(false);
      cargarDatos();
    } catch (err) {
      showToast(err.message || 'Error al registrar movimiento.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const itemsActuales = activeTab === 'ingresos' ? ingresos : egresos;

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* BARRA SUPERIOR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            CONTROL FINANCIERO / MOVIMIENTOS CONTABLES
          </div>
          <h1 className="cad-page-title">INGRESOS Y EGRESOS DE OBRA</h1>
          <p className="cad-page-subtitle">
            Auditoría y registro financiero por proyecto con trazabilidad estricta y segregación de roles.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button
            type="button"
            className="cad-btn cad-btn-primary"
            onClick={handleOpenModal}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            <span>{activeTab === 'ingresos' ? 'Nuevo Ingreso' : 'Nuevo Egreso'}</span>
          </button>
        </div>
      </div>

      {/* TARJETAS RESUMEN KPI */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div className="cad-panel" style={{ padding: '16px 20px', borderLeft: '4px solid #2D5A33' }}>
          <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.05em' }}>
            TOTAL INGRESOS REGISTRADOS
          </div>
          <div style={{ fontSize: '20px', fontWeight: 800, color: '#2D5A33', marginTop: '6px' }}>
            ${totalIngresos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            {ingresos.length} transacciones registradas
          </div>
        </div>

        <div className="cad-panel" style={{ padding: '16px 20px', borderLeft: '4px solid #D66928' }}>
          <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.05em' }}>
            TOTAL EGRESOS EJECUTADOS
          </div>
          <div style={{ fontSize: '20px', fontWeight: 800, color: '#D66928', marginTop: '6px' }}>
            ${totalEgresos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            {egresos.length} transacciones registradas
          </div>
        </div>

        <div className="cad-panel" style={{ padding: '16px 20px', borderLeft: `4px solid ${balanceNeto >= 0 ? '#166534' : '#b91c1c'}` }}>
          <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.05em' }}>
            BALANCE FINANCIERO NETO
          </div>
          <div style={{ fontSize: '20px', fontWeight: 800, color: balanceNeto >= 0 ? '#166534' : '#b91c1c', marginTop: '6px' }}>
            ${balanceNeto.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            {balanceNeto >= 0 ? 'Superávit operativo' : 'Déficit financiero'}
          </div>
        </div>
      </div>

      {/* FILTROS Y PESTAÑAS */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginBottom: '16px' }}>
        <div style={{ display: 'flex', gap: '4px', background: '#e2e8f0', padding: '3px', borderRadius: '6px' }}>
          <button
            type="button"
            onClick={() => setActiveTab('ingresos')}
            style={{
              padding: '6px 16px',
              fontSize: '12px',
              fontWeight: 700,
              borderRadius: '4px',
              border: 'none',
              cursor: 'pointer',
              background: activeTab === 'ingresos' ? '#ffffff' : 'transparent',
              color: activeTab === 'ingresos' ? '#2D5A33' : '#475569',
              boxShadow: activeTab === 'ingresos' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
              transition: 'all 0.15s ease',
            }}
          >
            Ingresos ({ingresos.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('egresos')}
            style={{
              padding: '6px 16px',
              fontSize: '12px',
              fontWeight: 700,
              borderRadius: '4px',
              border: 'none',
              cursor: 'pointer',
              background: activeTab === 'egresos' ? '#ffffff' : 'transparent',
              color: activeTab === 'egresos' ? '#D66928' : '#475569',
              boxShadow: activeTab === 'egresos' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
              transition: 'all 0.15s ease',
            }}
          >
            Egresos ({egresos.length})
          </button>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <label htmlFor="filtro-proyecto" style={{ fontSize: '12px', fontWeight: 600, color: '#475569' }}>
            Filtrar Proyecto:
          </label>
          <select
            id="filtro-proyecto"
            value={selectedProyecto}
            onChange={(e) => setSelectedProyecto(e.target.value)}
            style={{
              padding: '6px 10px',
              borderRadius: '4px',
              border: '1px solid #cbd5e1',
              fontSize: '12px',
              background: '#ffffff',
              color: '#0f172a',
            }}
          >
            <option value="">Todos los proyectos autorizados</option>
            {proyectos.map((p) => (
              <option key={p.id_proyecto} value={p.id_proyecto}>
                #{p.id_proyecto} - {p.nombre}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '12px 16px', borderRadius: '6px', marginBottom: '16px', fontSize: '13px' }}>
          {error}
        </div>
      )}

      {/* TABLA DE REGISTROS */}
      <div className="cad-panel" style={{ padding: 0, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            Consultando registros financieros...
          </div>
        ) : itemsActuales.length === 0 ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            No se hallaron {activeTab} registrados para los criterios seleccionados.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="cad-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12.5px' }}>
              <thead>
                <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left' }}>
                  <th style={{ padding: '10px 14px', width: '60px' }}>#ID</th>
                  <th style={{ padding: '10px 14px' }}>Proyecto</th>
                  <th style={{ padding: '10px 14px' }}>Concepto</th>
                  <th style={{ padding: '10px 14px' }}>Fecha</th>
                  <th style={{ padding: '10px 14px', textAlign: 'right' }}>Monto</th>
                  <th style={{ padding: '10px 14px', width: '90px', textAlign: 'center' }}>Estado</th>
                </tr>
              </thead>
              <tbody>
                {itemsActuales.map((item) => {
                  const idItem = activeTab === 'ingresos' ? item.id_ingreso : item.id_egreso;
                  return (
                    <tr key={idItem} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '10px 14px', fontFamily: 'monospace', fontWeight: 700, color: '#64748b' }}>
                        #{idItem}
                      </td>
                      <td style={{ padding: '10px 14px', fontWeight: 600, color: '#0f172a' }}>
                        {item.proyecto || `Proyecto #${item.id_proyecto}`}
                      </td>
                      <td style={{ padding: '10px 14px', color: '#334155' }}>
                        {item.concepto}
                      </td>
                      <td style={{ padding: '10px 14px', color: '#64748b', fontSize: '12px' }}>
                        {item.fecha ? item.fecha.replace('T', ' ').substring(0, 16) : 'N/D'}
                      </td>
                      <td style={{ padding: '10px 14px', textAlign: 'right', fontWeight: 800, color: activeTab === 'ingresos' ? '#2D5A33' : '#D66928' }}>
                        ${Number(item.monto || 0).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                      </td>
                      <td style={{ padding: '10px 14px', textAlign: 'center' }}>
                        <span style={{ background: '#ecfdf5', color: '#166534', padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 700 }}>
                          Activo
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* MODAL REGISTRO */}
      {isModalOpen && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '16px' }}>
          <div className="cad-panel" style={{ width: '480px', maxWidth: '100%', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                REGISTRAR {activeTab === 'ingresos' ? 'INGRESO' : 'EGRESO'}
              </h3>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748b' }}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            <form onSubmit={handleRegistrar}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  PROYECTO OBJETIVO *
                </label>
                <select
                  value={formProyectoId}
                  onChange={(e) => setFormProyectoId(e.target.value)}
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px' }}
                >
                  <option value="">Seleccione proyecto...</option>
                  {proyectos.map((p) => (
                    <option key={p.id_proyecto} value={p.id_proyecto}>
                      #{p.id_proyecto} - {p.nombre}
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  CONCEPTO / DESCRIPCIÓN *
                </label>
                <input
                  type="text"
                  value={formConcepto}
                  onChange={(e) => setFormConcepto(e.target.value)}
                  placeholder="Ej: Anticipo cliente, compra acero corrugado..."
                  required
                  maxLength={250}
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  MONTO EN PESOS (COP) *
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={formMonto}
                  onChange={(e) => setFormMonto(e.target.value)}
                  placeholder="Ej: 5000000.00"
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="cad-btn cad-btn-secondary"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="cad-btn cad-btn-primary"
                  style={{ background: activeTab === 'ingresos' ? '#2D5A33' : '#D66928' }}
                >
                  {submitting ? 'Registrando...' : 'Confirmar Registro'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default FinanzasPage;
