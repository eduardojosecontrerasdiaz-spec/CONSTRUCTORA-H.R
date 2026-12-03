import { useState, useEffect } from 'react';
import { presupuestosService, materialesService } from '../../services/api';
import { formatCOP } from '../../utils/formatters';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { CadDialog } from '../../components/CadDialog';

export function HistorialPage() {
  const { puedeGestionar } = useAuth();
  const { showToast } = useToast();
  const [presupuestos, setPresupuestos] = useState([]);
  const [selectedPresupuestoId, setSelectedPresupuestoId] = useState(null);
  const [versionesMap, setVersionesMap] = useState({});
  const [materialesMap, setMaterialesMap] = useState({});
  const [loading, setLoading] = useState(true);
  const [creandoVersion, setCreandoVersion] = useState(false);
  const [promptDialogOpen, setPromptDialogOpen] = useState(false);
  const [modalVersionDetalle, setModalVersionDetalle] = useState(null);

  const cargarHistorial = async () => {
    try {
      setLoading(true);
      const [list, mats] = await Promise.all([
        presupuestosService.getAll(),
        materialesService.getAll().catch(() => []),
      ]);
      setPresupuestos(list);

      // Mapa de materiales para resolución de nombres
      const mMap = {};
      for (const m of mats) {
        mMap[m.id_material] = m;
      }
      setMaterialesMap(mMap);

      if (list && list.length > 0 && !selectedPresupuestoId) {
        setSelectedPresupuestoId(list[0].id_presupuesto);
      }

      // Cargar versiones para cada presupuesto
      const vMap = {};
      for (const p of list) {
        try {
          const vList = await presupuestosService.getVersiones(p.id_presupuesto);
          if (vList && vList.length > 0) {
            vMap[p.id_presupuesto] = vList;
          }
        } catch {
          // omitir errores individuales
        }
      }
      setVersionesMap(vMap);
    } catch (err) {
      console.error(err);
      showToast('Error al consultar el historial de versiones', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargarHistorial();
  }, []);

  const handleCrearInstantanea = () => {
    setPromptDialogOpen(true);
  };

  const confirmarCrearInstantanea = async (motivoTexto) => {
    setPromptDialogOpen(false);
    if (!selectedPresupuesto) return;

    try {
      setCreandoVersion(true);
      await presupuestosService.crearVersion(
        selectedPresupuesto.id_presupuesto,
        (motivoTexto && motivoTexto.trim()) || 'Instantánea de auditoría de presupuesto'
      );
      showToast('¡Instantánea guardada exitosamente en el historial auditado!', 'success');
      await cargarHistorial();
    } catch (err) {
      showToast(`Error al generar instantánea: ${err.message}`, 'error');
    } finally {
      setCreandoVersion(false);
    }
  };

  const selectedPresupuesto =
    presupuestos.find((p) => String(p.id_presupuesto) === String(selectedPresupuestoId)) ||
    presupuestos[0];

  const versionesActuales =
    selectedPresupuesto && versionesMap[selectedPresupuesto.id_presupuesto]
      ? versionesMap[selectedPresupuesto.id_presupuesto]
      : [];

  const fechaCreacion =
    selectedPresupuesto && selectedPresupuesto.fecha
      ? new Date(selectedPresupuesto.fecha).toLocaleDateString('es-ES')
      : '19/11/2026';

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADER TOPBAR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            PROYECTOS & CÁLCULOS / HISTORIAL Y AUDITORÍA DE VERSIONES
          </div>
          <h1 className="cad-page-title">HISTORIAL Y AUDITORÍA DE VERSIONES</h1>
          <p className="cad-page-subtitle">
            Trazabilidad de modificaciones, aprobaciones y versiones guardadas en presupuestos.
          </p>
        </div>

        {presupuestos.length > 1 && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '12px', fontWeight: 600, color: '#64748b' }}>Presupuesto:</span>
            <select
              value={selectedPresupuestoId || ''}
              onChange={(e) => setSelectedPresupuestoId(Number(e.target.value))}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                border: '1px solid #cbd5e1',
                fontSize: '13px',
                backgroundColor: '#ffffff',
                fontWeight: 600,
                color: '#0f172a',
              }}
            >
              {presupuestos.map((p) => (
                <option key={p.id_presupuesto} value={p.id_presupuesto}>
                  #{p.id_presupuesto} — {p.categoria} ({formatCOP(p.monto_total)})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '60px', color: '#64748b' }}>
          Consultando registros de auditoría y versiones...
        </div>
      ) : !selectedPresupuesto ? (
        <div className="cad-panel" style={{ padding: '60px', textAlign: 'center', color: '#64748b' }}>
          No hay presupuestos registrados en el sistema para auditar.
        </div>
      ) : (
        <section className="cad-panel" style={{ padding: '24px' }}>
          {/* HEADER DEL PRESUPUESTO SELECCIONADO */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '12px',
              paddingBottom: '20px',
              borderBottom: '1px solid #e2e8f0',
              marginBottom: '20px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
              <div
                style={{
                  width: '40px',
                  height: '40px',
                  borderRadius: '8px',
                  background: '#f1f5f9',
                  border: '1px solid #e2e8f0',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#2D5A33' }}>
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="16" y1="13" x2="8" y2="13" />
                  <line x1="16" y1="17" x2="8" y2="17" />
                </svg>
              </div>
              <div>
                <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#0f172a', margin: '0 0 3px 0' }}>
                  Presupuesto #{selectedPresupuesto.id_presupuesto} — {selectedPresupuesto.categoria}
                </h3>
                <div style={{ fontSize: '12px', color: '#64748b' }}>
                  Proyecto ID: {selectedPresupuesto.id_proyecto} • Creado el {fechaCreacion}
                </div>
              </div>
            </div>

            <div style={{ fontSize: '18px', fontWeight: 800, color: '#0f172a', fontFamily: 'monospace' }}>
              Monto Actual: {formatCOP(selectedPresupuesto.monto_total)}
            </div>
          </div>

          {/* SUBHEADER: INSTANTÁNEAS Y VERSIONES AUDITADAS */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ fontSize: '13.5px', fontWeight: 700, color: '#334155' }}>
              Instantáneas y Versiones Auditadas ({versionesActuales.length})
            </div>

            {puedeGestionar && versionesActuales.length > 0 && (
              <button
                type="button"
                className="cad-btn-primary"
                onClick={() => handleCrearInstantanea(selectedPresupuesto.id_presupuesto)}
                disabled={creandoVersion}
                style={{ padding: '6px 14px', fontSize: '12px' }}
              >
                + Crear Nueva Instantánea
              </button>
            )}
          </div>

          {/* ESTADO VACÍO CON ILUSTRACIÓN DE PLANO TÉCNICO CAD Y COMPÁS */}
          {versionesActuales.length === 0 ? (
            <div className="cad-blueprint-empty-box">
              {/* VECTOR BLUEPRINT ILLUSTRATION */}
              <div style={{ width: '260px', height: '170px', marginBottom: '16px' }}>
                <svg
                  viewBox="0 0 280 180"
                  fill="none"
                  xmlns="http://www.w3.org/2000/svg"
                  style={{ width: '100%', height: '100%' }}
                >
                  {/* Subtle isometric grid background */}
                  <g opacity="0.35" stroke="#94a3b8" strokeWidth="0.75" strokeDasharray="3 3">
                    <line x1="20" y1="90" x2="140" y2="20" />
                    <line x1="60" y1="120" x2="180" y2="40" />
                    <line x1="100" y1="150" x2="220" y2="70" />
                    <line x1="140" y1="160" x2="260" y2="90" />

                    <line x1="260" y1="90" x2="140" y2="20" />
                    <line x1="220" y1="120" x2="100" y2="40" />
                    <line x1="180" y1="150" x2="60" y2="70" />
                    <line x1="140" y1="160" x2="20" y2="90" />
                  </g>

                  {/* Isometric drafting sheet */}
                  <polygon
                    points="140,25 240,82 140,140 40,82"
                    fill="#ffffff"
                    stroke="#475569"
                    strokeWidth="1.5"
                  />
                  <polygon
                    points="140,32 230,83 140,133 50,83"
                    fill="#f8fafc"
                    stroke="#94a3b8"
                    strokeWidth="1"
                  />

                  {/* Floor plan layout lines on sheet */}
                  <polygon
                    points="140,45 205,82 140,120 75,82"
                    fill="none"
                    stroke="#334155"
                    strokeWidth="1.5"
                  />
                  {/* Internal rooms */}
                  <line x1="140" y1="45" x2="140" y2="120" stroke="#475569" strokeWidth="1.2" />
                  <line x1="107" y1="63" x2="172" y2="101" stroke="#475569" strokeWidth="1.2" />
                  <line x1="172" y1="63" x2="107" y2="101" stroke="#475569" strokeWidth="1.2" />
                  {/* Doorway / opening symbol */}
                  <path d="M 125,72 A 12,12 0 0,1 138,80" fill="none" stroke="#ea580c" strokeWidth="1.2" />

                  {/* Ruler tool placed alongside sheet */}
                  <g transform="translate(150, 105) rotate(30)">
                    <rect
                      x="0"
                      y="0"
                      width="90"
                      height="14"
                      rx="2"
                      fill="#e2e8f0"
                      stroke="#475569"
                      strokeWidth="1.2"
                    />
                    {/* Tick marks */}
                    {[...Array(15)].map((_, i) => (
                      <line
                        key={i}
                        x1={6 + i * 5.5}
                        y1="0"
                        x2={6 + i * 5.5}
                        y2={i % 5 === 0 ? 7 : 4}
                        stroke="#475569"
                        strokeWidth="0.8"
                      />
                    ))}
                  </g>

                  {/* Drafting Compass Tool */}
                  <g transform="translate(50, 105)">
                    {/* Compass hinge */}
                    <circle cx="20" cy="10" r="5" fill="#e2e8f0" stroke="#334155" strokeWidth="1.5" />
                    <circle cx="20" cy="10" r="2" fill="#334155" />
                    {/* Compass top knob */}
                    <rect x="18" y="2" width="4" height="6" rx="1" fill="#475569" />
                    {/* Left needle arm */}
                    <line x1="18" y1="13" x2="5" y2="52" stroke="#334155" strokeWidth="2.5" strokeLinecap="round" />
                    <line x1="5" y1="52" x2="2" y2="62" stroke="#64748b" strokeWidth="1.2" />
                    {/* Right pencil arm */}
                    <line x1="22" y1="13" x2="35" y2="52" stroke="#334155" strokeWidth="2.5" strokeLinecap="round" />
                    <rect x="33" y="48" width="5" height="12" fill="#ea580c" stroke="#334155" strokeWidth="0.8" />
                    <polygon points="33,60 38,60 35.5,67" fill="#cbd5e1" stroke="#334155" strokeWidth="0.6" />
                    <polygon points="34.5,64 36.5,64 35.5,67" fill="#0f172a" />
                  </g>
                </svg>
              </div>

              <div style={{ fontSize: '14px', fontWeight: 700, color: '#0f172a', marginBottom: '6px' }}>
                No se han generado versiones históricas para este presupuesto.
              </div>
              <div style={{ fontSize: '13px', color: '#64748b', maxWidth: '440px', lineHeight: 1.5, marginBottom: '20px' }}>
                Las instantáneas guardadas y versiones auditadas aparecerán aquí en orden cronológico.
              </div>

              {puedeGestionar && (
                <button
                  type="button"
                  className="cad-btn-primary"
                  onClick={() => handleCrearInstantanea(selectedPresupuesto.id_presupuesto)}
                  disabled={creandoVersion}
                >
                  <span>+</span>
                  <span>{creandoVersion ? 'Generando...' : 'Crear Primera Instantánea'}</span>
                </button>
              )}
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {versionesActuales.map((v) => (
                <div
                  key={v.id_version}
                  style={{
                    background: '#ffffff',
                    border: '1px solid #cbd5e1',
                    borderRadius: '10px',
                    padding: '16px 20px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: '12px',
                    boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
                      <span
                        style={{
                          background: '#dcfce7',
                          color: '#15803d',
                          fontWeight: 700,
                          fontSize: '12px',
                          padding: '2px 8px',
                          borderRadius: '4px',
                          fontFamily: 'monospace',
                        }}
                      >
                        Versión #{v.numero_version}
                      </span>
                      <strong style={{ fontSize: '14.5px', color: '#0f172a' }}>
                        {formatCOP(v.monto_total)}
                      </strong>
                    </div>

                    <div style={{ fontSize: '13px', color: '#475569' }}>
                      {v.motivo || 'Instantánea de auditoría de presupuesto'}
                    </div>

                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px', fontFamily: 'monospace' }}>
                      Auditado el {v.fecha_creacion ? new Date(v.fecha_creacion).toLocaleString('es-ES') : '19/11/2026'}
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      type="button"
                      className="cad-btn-outline"
                      onClick={() => setModalVersionDetalle(v)}
                      style={{ fontSize: '12px', padding: '6px 12px', cursor: 'pointer' }}
                    >
                      Ver Detalle Auditado
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* DIÁLOGO CAD PARA CREAR NUEVA INSTANTÁNEA */}
      <CadDialog
        isOpen={promptDialogOpen}
        title="NUEVA INSTANTÁNEA DE AUDITORÍA"
        message="Ingresa el motivo del versionado para congelar una instantánea inmutable en el historial:"
        type="prompt"
        placeholder="Ej: Línea base de costos para licitación, Ajuste IPC..."
        defaultValue="Línea base auditada de presupuesto"
        confirmText="Guardar Instantánea"
        cancelText="Cancelar"
        onConfirm={confirmarCrearInstantanea}
        onCancel={() => setPromptDialogOpen(false)}
      />

      {/* MODAL DETALLE DE VERSIÓN AUDITADA */}
      {modalVersionDetalle && (
        <div
          className="figma-modal-backdrop"
          onClick={() => setModalVersionDetalle(null)}
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.7)',
            backdropFilter: 'blur(3px)',
            zIndex: 999999,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px',
            animation: 'cadSlideIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
          }}
        >
          <div
            className="figma-modal-box"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            style={{
              backgroundColor: '#ffffff',
              borderRadius: '12px',
              width: '100%',
              maxWidth: '850px',
              maxHeight: '90vh',
              display: 'flex',
              flexDirection: 'column',
              boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.4)',
              border: '1px solid #cbd5e1',
              overflow: 'hidden',
            }}
          >
            {/* ENCABEZADO */}
            <div
              style={{
                backgroundColor: '#0f172a',
                padding: '16px 24px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                borderBottom: '2px solid #2D5A33',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span
                    style={{
                      background: '#22c55e',
                      color: '#0f172a',
                      fontSize: '11px',
                      fontWeight: 800,
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontFamily: 'monospace',
                    }}
                  >
                    VERSIÓN #{modalVersionDetalle.numero_version} (INMUTABLE)
                  </span>
                  <span style={{ color: '#94a3b8', fontSize: '12px' }}>• Snapshot de Auditoría</span>
                </div>
                <h2 style={{ margin: '6px 0 0', fontSize: '16px', color: '#f8fafc', fontWeight: 700 }}>
                  Detalle Histórico — Presupuesto #{modalVersionDetalle.id_presupuesto}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setModalVersionDetalle(null)}
                style={{
                  background: 'none',
                  border: 'none',
                  color: '#94a3b8',
                  cursor: 'pointer',
                  padding: '4px',
                  display: 'flex',
                }}
                aria-label="Cerrar modal"
              >
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            {/* CONTENIDO CON SCROLL */}
            <div style={{ padding: '24px', overflowY: 'auto', flex: 1 }}>
              {/* METADATOS Y COMPARATIVA */}
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
                  gap: '14px',
                  backgroundColor: '#f8fafc',
                  padding: '16px',
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  marginBottom: '20px',
                }}
              >
                <div>
                  <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 600 }}>
                    Motivo Registrado
                  </div>
                  <div style={{ fontSize: '13.5px', color: '#0f172a', fontWeight: 600, marginTop: '2px' }}>
                    {modalVersionDetalle.motivo || 'Línea base inicial del presupuesto'}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 600 }}>
                    Fecha y Hora Auditada
                  </div>
                  <div style={{ fontSize: '13px', color: '#0f172a', fontFamily: 'monospace', marginTop: '2px' }}>
                    {modalVersionDetalle.fecha_creacion
                      ? new Date(modalVersionDetalle.fecha_creacion).toLocaleString('es-CO')
                      : 'N/A'}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 600 }}>
                    Monto Total Congelado
                  </div>
                  <div style={{ fontSize: '17px', color: '#2D5A33', fontWeight: 800, fontFamily: 'monospace', marginTop: '2px' }}>
                    {formatCOP(modalVersionDetalle.monto_total)}
                  </div>
                </div>
              </div>

              {/* ANÁLISIS DE DIFERENCIA CON EL PRESUPUESTO ACTUAL */}
              {selectedPresupuesto && (
                <div
                  style={{
                    padding: '12px 16px',
                    borderRadius: '8px',
                    backgroundColor:
                      Number(modalVersionDetalle.monto_total) === Number(selectedPresupuesto.monto_total)
                        ? '#ecfdf5'
                        : '#eff6ff',
                    border:
                      Number(modalVersionDetalle.monto_total) === Number(selectedPresupuesto.monto_total)
                        ? '1px solid #a7f3d0'
                        : '1px solid #bfdbfe',
                    color:
                      Number(modalVersionDetalle.monto_total) === Number(selectedPresupuesto.monto_total)
                        ? '#065f46'
                        : '#1e40af',
                    fontSize: '13px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: '20px',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <circle cx="12" cy="12" r="10" />
                      <line x1="12" y1="16" x2="12" y2="12" />
                      <line x1="12" y1="8" x2="12.01" y2="8" />
                    </svg>
                    <span>
                      {Number(modalVersionDetalle.monto_total) === Number(selectedPresupuesto.monto_total)
                        ? 'El costo de esta versión coincide al 100% con el monto activo actual del presupuesto.'
                        : `Variación respecto al monto activo actual (${formatCOP(selectedPresupuesto.monto_total)}): ${
                            Number(modalVersionDetalle.monto_total) > Number(selectedPresupuesto.monto_total)
                              ? `+${formatCOP(Number(modalVersionDetalle.monto_total) - Number(selectedPresupuesto.monto_total))}`
                              : `-${formatCOP(Number(selectedPresupuesto.monto_total) - Number(modalVersionDetalle.monto_total))}`
                          }`}
                    </span>
                  </div>
                  <span style={{ fontWeight: 700, fontSize: '11px', textTransform: 'uppercase' }}>
                    {modalVersionDetalle.estado || 'Activa'}
                  </span>
                </div>
              )}

              {/* TABLA DE PARTIDAS CONGELADAS */}
              <div style={{ marginBottom: '10px' }}>
                <h4 style={{ margin: '0 0 10px', fontSize: '13.5px', color: '#0f172a', fontWeight: 700 }}>
                  Partidas e Insumos Congelados en esta Versión ({modalVersionDetalle.detalles?.length || 0})
                </h4>

                {(!modalVersionDetalle.detalles || modalVersionDetalle.detalles.length === 0) ? (
                  <div style={{ padding: '30px', textAlign: 'center', color: '#64748b', background: '#f8fafc', borderRadius: '8px' }}>
                    Esta versión representa una línea base general de presupuesto sin partidas desglosadas.
                  </div>
                ) : (
                  <div style={{ border: '1px solid #cbd5e1', borderRadius: '8px', overflow: 'hidden' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12.5px' }}>
                      <thead style={{ backgroundColor: '#f1f5f9', borderBottom: '1px solid #cbd5e1', textAlign: 'left' }}>
                        <tr>
                          <th style={{ padding: '10px 14px', color: '#475569', fontWeight: 700 }}>MATERIAL / INSUMO</th>
                          <th style={{ padding: '10px 14px', color: '#475569', fontWeight: 700 }}>CANTIDAD</th>
                          <th style={{ padding: '10px 14px', color: '#475569', fontWeight: 700 }}>P. UNITARIO</th>
                          <th style={{ padding: '10px 14px', color: '#475569', fontWeight: 700, textAlign: 'right' }}>SUBTOTAL</th>
                          <th style={{ padding: '10px 14px', color: '#475569', fontWeight: 700 }}>PROVEEDOR</th>
                        </tr>
                      </thead>
                      <tbody>
                        {modalVersionDetalle.detalles.map((d, idx) => {
                          const matInfo = materialesMap[d.id_material];
                          return (
                            <tr
                              key={d.id_detalle_version || idx}
                              style={{
                                borderBottom: '1px solid #f1f5f9',
                                backgroundColor: idx % 2 === 0 ? '#ffffff' : '#fcfcfc',
                              }}
                            >
                              <td style={{ padding: '10px 14px', fontWeight: 600, color: '#0f172a' }}>
                                {matInfo ? matInfo.nombre : `Insumo ID #${d.id_material}`}
                                {matInfo?.unidad_medida && (
                                  <span style={{ fontSize: '11px', color: '#64748b', marginLeft: '6px' }}>
                                    ({matInfo.unidad_medida})
                                  </span>
                                )}
                              </td>
                              <td style={{ padding: '10px 14px', color: '#334155', fontFamily: 'monospace' }}>
                                {Number(d.cantidad).toLocaleString('es-CO')}
                              </td>
                              <td style={{ padding: '10px 14px', color: '#334155', fontFamily: 'monospace' }}>
                                {formatCOP(d.precio_unitario)}
                              </td>
                              <td style={{ padding: '10px 14px', textAlign: 'right', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                                {formatCOP(d.subtotal)}
                              </td>
                              <td style={{ padding: '10px 14px', color: '#64748b', fontSize: '11.5px' }}>
                                {d.proveedor || 'Catálogo Base'}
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

            {/* FOOTER */}
            <div
              style={{
                backgroundColor: '#f8fafc',
                padding: '14px 24px',
                display: 'flex',
                justifyContent: 'flex-end',
                borderTop: '1px solid #e2e8f0',
              }}
            >
              <button
                type="button"
                className="cad-btn-primary"
                onClick={() => setModalVersionDetalle(null)}
                style={{ padding: '8px 20px', fontSize: '13px', cursor: 'pointer' }}
              >
                Cerrar Detalle
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default HistorialPage;
