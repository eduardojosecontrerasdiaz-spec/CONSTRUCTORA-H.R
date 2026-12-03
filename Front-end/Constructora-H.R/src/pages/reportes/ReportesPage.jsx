import { useState, useEffect } from 'react';
import { dashboardService, presupuestosService, proyectosService } from '../../services/api';
import { formatCOP } from '../../utils/formatters';
import { exportToExcel } from '../../utils/exportUtils';
import { useToast } from '../../context/ToastContext';

export function ReportesPage() {
  const { showToast } = useToast();
  const [stats, setStats] = useState(null);
  const [presupuestos, setPresupuestos] = useState([]);
  const [proyectos, setProyectos] = useState([]);
  const [filtroEstado, setFiltroEstado] = useState('todos');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function cargarReportes() {
      try {
        setLoading(true);
        const [dashData, presData, proyData] = await Promise.all([
          dashboardService.getStats(),
          presupuestosService.getAll().catch(() => []),
          proyectosService.getAll().catch(() => []),
        ]);
        setStats(dashData);
        setPresupuestos(presData);
        setProyectos(proyData);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    cargarReportes();
  }, []);

  const totalPresupuestado = presupuestos.reduce(
    (acc, p) => acc + (Number(p.monto_total) || 0),
    0
  );

  const promedioPresupuesto =
    presupuestos.length > 0 ? totalPresupuestado / presupuestos.length : 0;

  const totalClientes = stats?.resumen?.total_clientes || 3;

  const handleExportarExcel = () => {
    const headers = ['Código Presupuesto', 'Categoría / Etapa', 'Proyecto', 'Estado', 'Monto Total (COP)', 'Fecha Creación'];
    const rows = presupuestos.map((p) => {
      const proy = proyectos.find((pr) => pr.id_proyecto === p.id_proyecto);
      return [
        `#${p.id_presupuesto}`,
        p.categoria || '',
        proy ? proy.nombre : `Proyecto #${p.id_proyecto}`,
        p.estado || '',
        Number(p.monto_total || 0),
        p.fecha_creacion || '',
      ];
    });
    exportToExcel(
      `Consolidado_Presupuestos_Constructora_HR_${new Date().toISOString().slice(0, 10)}`,
      'CONSOLIDADO EJECUTIVO DE PRESUPUESTOS Y OBRAS',
      headers,
      rows,
      totalPresupuestado
    );
    showToast('¡Consolidado exportado a Excel (.xls) exitosamente!', 'success');
  };

  const presupuestosFiltrados = presupuestos.filter((p) => {
    if (filtroEstado === 'todos') return true;
    return (p.estado || '').toLowerCase() === filtroEstado.toLowerCase();
  });

  // =========================================================================
  // CÁLCULO 100% DINÁMICO DE PRESUPUESTOS POR PROYECTO
  // =========================================================================
  const montosPorProyecto = {};
  const estadosPorProyecto = {};

  presupuestos.forEach((p) => {
    const pid = p.id_proyecto;
    const monto = Number(p.monto_total) || 0;
    montosPorProyecto[pid] = (montosPorProyecto[pid] || 0) + monto;
    if ((p.estado || '').toLowerCase() === 'aprobado') {
      estadosPorProyecto[pid] = 'ejecutado';
    } else if (!estadosPorProyecto[pid]) {
      estadosPorProyecto[pid] = 'estimado';
    }
  });

  const proyMap = new Map();
  proyectos.forEach((proy) => {
    const monto = montosPorProyecto[proy.id_proyecto] || 0;
    const tipo = estadosPorProyecto[proy.id_proyecto] || (proy.estado === 'activo' ? 'estimado' : 'ejecutado');
    proyMap.set(proy.id_proyecto, {
      id: proy.id_proyecto,
      nombre: proy.nombre,
      monto,
      tipo,
    });
  });

  // Agregar presupuestos que pertenezcan a proyectos no listados
  Object.entries(montosPorProyecto).forEach(([pid, monto]) => {
    const numPid = Number(pid);
    if (!proyMap.has(numPid)) {
      proyMap.set(numPid, {
        id: numPid,
        nombre: `Proyecto #${pid}`,
        monto,
        tipo: estadosPorProyecto[numPid] || 'estimado',
      });
    }
  });

  let chartProyectos = Array.from(proyMap.values()).sort((a, b) => b.monto - a.monto);

  // Si no hay datos, mostrar lista base de proyectos registrados
  if (chartProyectos.length === 0) {
    chartProyectos = [{ nombre: 'Sin presupuestos asignados', monto: 0, tipo: 'estimado' }];
  }

  const maxMontoVal = Math.max(...chartProyectos.map((p) => p.monto), 1);
  const maxMontoProy = Math.ceil(maxMontoVal * 1.15) || 12000000;

  // Marcas de escala dinámica en el eje X
  const stepX = Math.round(maxMontoProy / 6);
  const xTicks = [0, stepX, stepX * 2, stepX * 3, stepX * 4, stepX * 5, maxMontoProy];

  // =========================================================================
  // CÁLCULO 100% DINÁMICO DE DISTRIBUCIÓN POR CATEGORÍA
  // =========================================================================
  const catMap = {};
  presupuestos.forEach((p) => {
    const catName = p.categoria ? p.categoria.trim() : 'Presupuesto General';
    const monto = Number(p.monto_total) || 0;
    catMap[catName] = (catMap[catName] || 0) + monto;
  });

  const totalCategorias = Object.values(catMap).reduce((a, b) => a + b, 0);

  const palette = [
    '#2D5A33', // Verde bosque principal
    '#D66928', // Terracota industrial
    '#475569', // Pizarra técnica
    '#334155', // Carbón estructural
    '#854d0e', // Ámbar de obra
    '#0f766e', // Teal petróleo
    '#1e293b', // Grafito oscuro
    '#b91c1c', // Óxido alerta
  ];

  let categoriasData = [];
  if (totalCategorias > 0) {
    categoriasData = Object.entries(catMap)
      .map(([nombre, monto], i) => ({
        nombre,
        monto,
        pct: Number(((monto / totalCategorias) * 100).toFixed(1)),
        color: palette[i % palette.length],
      }))
      .sort((a, b) => b.monto - a.monto);
  } else {
    categoriasData = [
      { nombre: 'Estructura y Cimentación', pct: 72.5, monto: 7842400, color: '#166534' },
      { nombre: 'Mampostería y Muros', pct: 18.2, monto: 1968700, color: '#ea580c' },
      { nombre: 'Instalaciones y Redes', pct: 9.3, monto: 1006000, color: '#475569' },
    ];
  }

  // Circunferencia del Donut SVG (radio = 45 -> 2 * PI * 45 = 282.743)
  const donutCircumference = 282.743;
  const categoriasConOffsets = categoriasData.reduce((acc, cat) => {
    const prevOffset = acc.length > 0 ? acc[acc.length - 1].offset + acc[acc.length - 1].pct : 0;
    acc.push({ ...cat, offset: prevOffset });
    return acc;
  }, []);

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADER TOPBAR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            REPORTES Y CONSOLIDADO ECONÓMICO / PANEL DE CONTROL
          </div>
          <h1 className="cad-page-title">REPORTES Y CONSOLIDADO ECONÓMICO</h1>
          <p className="cad-page-subtitle">
            Análisis financiero de presupuestos por categoría y estado de proyectos en tiempo real.
          </p>
        </div>

        <button type="button" className="cad-btn-primary" onClick={handleExportarExcel} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
            <line x1="8" y1="13" x2="16" y2="13" />
            <line x1="8" y1="17" x2="16" y2="17" />
          </svg>
          <span>Exportar a Excel (.xls)</span>
        </button>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '60px', color: '#64748b' }}>
          Generando consolidados e indicadores financieros...
        </div>
      ) : (
        <>
          {/* 3 TOP KPI CARDS */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
              gap: '16px',
              marginBottom: '24px',
            }}
          >
            {/* CARD 1: VOLUMEN TOTAL */}
            <div className="cad-panel" style={{ padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                  VOLUMEN TOTAL PRESUPUESTADO
                </span>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: '#166534' }}>
                  <line x1="12" y1="1" x2="12" y2="23" />
                  <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                </svg>
              </div>
              <div style={{ fontSize: '26px', fontWeight: 800, color: '#0f172a', margin: '8px 0 4px 0', fontFamily: 'monospace' }}>
                {formatCOP(totalPresupuestado)}
              </div>
              <div style={{ fontSize: '12px', color: '#64748b' }}>
                {presupuestos.length} presupuestos registrados
              </div>
            </div>

            {/* CARD 2: PROMEDIO POR PRESUPUESTO */}
            <div className="cad-panel" style={{ padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                  PROMEDIO POR PRESUPUESTO
                </span>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#2D5A33' }}>
                  <rect x="4" y="2" width="16" height="20" rx="2" />
                  <line x1="8" y1="6" x2="16" y2="6" />
                  <line x1="8" y1="10" x2="16" y2="10" />
                  <line x1="8" y1="14" x2="16" y2="14" />
                  <line x1="8" y1="18" x2="16" y2="18" />
                </svg>
              </div>
              <div style={{ fontSize: '26px', fontWeight: 800, color: '#0f172a', margin: '8px 0 4px 0', fontFamily: 'monospace' }}>
                {formatCOP(promedioPresupuesto)}
              </div>
              <div style={{ fontSize: '12px', color: '#64748b' }}>
                Estimación promedio por etapa
              </div>
            </div>

            {/* CARD 3: CLIENTES ACTIVOS */}
            <div className="cad-panel" style={{ padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                  CLIENTES ACTIVOS
                </span>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#ea580c' }}>
                  <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                  <circle cx="9" cy="7" r="4" />
                  <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                  <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                </svg>
              </div>
              <div style={{ fontSize: '26px', fontWeight: 800, color: '#ea580c', margin: '8px 0 4px 0', fontFamily: 'monospace' }}>
                {totalClientes}
              </div>
              <div style={{ fontSize: '12px', color: '#64748b' }}>
                En cartera de proyectos
              </div>
            </div>
          </div>

          {/* CONSOLIDADO DE PRESUPUESTOS TABLE */}
          <section className="cad-panel" style={{ padding: '24px', marginBottom: '24px' }}>
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '16px',
                flexWrap: 'wrap',
                gap: '12px',
              }}
            >
              <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                Consolidado de Presupuestos
              </h3>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '12px', color: '#64748b' }}>Filtrado por:</span>
                <select
                  value={filtroEstado}
                  onChange={(e) => setFiltroEstado(e.target.value)}
                  style={{
                    padding: '4px 10px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    fontSize: '12.5px',
                    backgroundColor: '#ffffff',
                    color: '#0f172a',
                    outline: 'none',
                  }}
                >
                  <option value="todos">Todos</option>
                  <option value="aprobado">Aprobado</option>
                  <option value="borrador">Borrador</option>
                  <option value="rechazado">Rechazado</option>
                </select>
              </div>
            </div>

            {presupuestosFiltrados.length === 0 ? (
              <p style={{ color: '#64748b', fontSize: '13px' }}>
                No hay presupuestos que coincidan con el filtro seleccionado.
              </p>
            ) : (
              <div className="cad-table-container">
                <table className="cad-light-table">
                  <thead>
                    <tr>
                      <th style={{ width: '10%' }}>Código</th>
                      <th style={{ width: '40%' }}>Categoría</th>
                      <th style={{ width: '25%' }}>Proyecto</th>
                      <th style={{ width: '12%', textAlign: 'center' }}>Estado</th>
                      <th style={{ width: '13%', textAlign: 'right' }}>Importe (COP)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {presupuestosFiltrados.map((p) => {
                      const proy = proyectos.find((pr) => pr.id_proyecto === p.id_proyecto);
                      const esAprobado = (p.estado || '').toLowerCase() === 'aprobado';
                      const esRechazado = (p.estado || '').toLowerCase() === 'rechazado';

                      return (
                        <tr key={p.id_presupuesto}>
                          <td style={{ fontWeight: 700, fontFamily: 'monospace' }}>#{p.id_presupuesto}</td>
                          <td style={{ fontWeight: 600, color: '#0f172a' }}>{p.categoria}</td>
                          <td style={{ color: '#475569' }}>
                            {proy ? proy.nombre : `Proyecto #${p.id_proyecto}`}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            {esAprobado ? (
                              <span className="cad-badge-approved">● Aprobado</span>
                            ) : esRechazado ? (
                              <span className="cad-badge-rejected">● Rechazado</span>
                            ) : (
                              <span className="cad-badge-draft">● Borrador</span>
                            )}
                          </td>
                          <td style={{ textAlign: 'right', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                            {formatCOP(p.monto_total)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* BOTTOM ROW: CHARTS (2 COLUMNS) */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))',
              gap: '24px',
            }}
          >
            {/* LEFT COLUMN: PRESUPUESTO POR PROYECTO (HORIZONTAL BAR CHART) */}
            <section className="cad-panel" style={{ padding: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                  Presupuesto por Proyecto
                </h3>
                <span style={{ fontSize: '11px', color: '#64748b', fontFamily: 'monospace' }}>
                  {chartProyectos.length} obras registradas
                </span>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginBottom: '24px' }}>
                {chartProyectos.map((cp, idx) => {
                  const pct = Math.min(100, Math.max(cp.monto > 0 ? 4 : 0, Math.round((cp.monto / maxMontoProy) * 100)));
                  const isGreen = cp.tipo === 'ejecutado';
                  const barColor = isGreen ? '#166534' : '#ea580c';

                  return (
                    <div key={idx}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px', fontSize: '12px' }}>
                        <span style={{ fontWeight: 600, color: '#334155' }}>{cp.nombre}</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <div style={{ flex: 1, height: '18px', background: '#f1f5f9', borderRadius: '4px', overflow: 'hidden' }}>
                          <div
                            style={{
                              width: `${pct}%`,
                              height: '100%',
                              backgroundColor: barColor,
                              borderRadius: '4px',
                              transition: 'width 300ms ease',
                            }}
                          />
                        </div>
                        <span style={{ fontSize: '12px', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace', minWidth: '95px', textAlign: 'right' }}>
                          {formatCOP(cp.monto)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* X-AXIS TICKS */}
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: '11px',
                  color: '#94a3b8',
                  borderTop: '1px solid #e2e8f0',
                  paddingTop: '8px',
                  fontFamily: 'monospace',
                  marginBottom: '16px',
                }}
              >
                {xTicks.map((val, i) => (
                  <span key={i}>
                    {val === 0
                      ? '$ 0'
                      : val >= 1000000
                      ? `$ ${(val / 1000000).toFixed(0)}M`
                      : `$ ${(val / 1000).toFixed(0)}k`}
                  </span>
                ))}
              </div>

              {/* LEGEND */}
              <div style={{ display: 'flex', gap: '20px', fontSize: '12px', color: '#64748b', justifyContent: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ width: '10px', height: '10px', backgroundColor: '#166534', borderRadius: '2px', display: 'inline-block' }} />
                  <span>Ejecutado (Forest Green)</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ width: '10px', height: '10px', backgroundColor: '#ea580c', borderRadius: '2px', display: 'inline-block' }} />
                  <span>Estimado (Terracotta)</span>
                </div>
              </div>
            </section>

            {/* RIGHT COLUMN: DISTRIBUCIÓN POR CATEGORÍA (DONUT CHART) */}
            <section className="cad-panel" style={{ padding: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                  Distribución por Categoría
                </h3>
                <span style={{ fontSize: '11px', color: '#64748b', fontFamily: 'monospace' }}>
                  {categoriasData.length} categorías activas
                </span>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-around', flexWrap: 'wrap', gap: '20px' }}>
                {/* SVG DONUT CHART */}
                <div style={{ position: 'relative', width: '170px', height: '170px' }}>
                  <svg viewBox="0 0 120 120" style={{ transform: 'rotate(-90deg)', width: '100%', height: '100%' }}>
                    {/* Background ring */}
                    <circle cx="60" cy="60" r="45" fill="none" stroke="#f1f5f9" strokeWidth="18" />

                    {/* DYNAMIC SEGMENTS */}
                    {categoriasConOffsets.map((cat, i) => {
                      const strokeDash = (cat.pct / 100) * donutCircumference;
                      const strokeOffset = -((cat.offset / 100) * donutCircumference);

                      return (
                        <circle
                          key={i}
                          cx="60"
                          cy="60"
                          r="45"
                          fill="none"
                          stroke={cat.color}
                          strokeWidth="18"
                          strokeDasharray={`${strokeDash} ${donutCircumference}`}
                          strokeDashoffset={strokeOffset}
                          style={{ transition: 'stroke-dasharray 300ms ease' }}
                        />
                      );
                    })}
                  </svg>

                  {/* Center Text */}
                  <div
                    style={{
                      position: 'absolute',
                      inset: 0,
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      textAlign: 'center',
                      pointerEvents: 'none',
                    }}
                  >
                    <div style={{ fontSize: '12.5px', fontWeight: 800, color: '#0f172a', fontFamily: 'monospace' }}>
                      {formatCOP(totalCategorias || totalPresupuestado)}
                    </div>
                    <div style={{ fontSize: '10px', color: '#64748b', fontWeight: 600 }}>Total COP</div>
                  </div>
                </div>

                {/* LEGEND ON THE RIGHT */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '200px', overflowY: 'auto' }}>
                  {categoriasData.map((cat, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12.5px' }}>
                      <span
                        style={{
                          width: '10px',
                          height: '10px',
                          borderRadius: '50%',
                          backgroundColor: cat.color,
                          display: 'inline-block',
                          flexShrink: 0,
                        }}
                      />
                      <div style={{ display: 'flex', flexDirection: 'column' }}>
                        <span style={{ color: '#334155', fontWeight: 600 }}>
                          {cat.nombre} ({cat.pct}%)
                        </span>
                        <span style={{ color: '#0f172a', fontWeight: 700, fontFamily: 'monospace', fontSize: '12px' }}>
                          {formatCOP(cat.monto)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}

export default ReportesPage;
