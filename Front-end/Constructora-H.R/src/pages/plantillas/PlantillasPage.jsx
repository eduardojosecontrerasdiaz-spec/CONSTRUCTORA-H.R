import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { plantillasService, materialesService } from '../../services/api';
import { formatCOP } from '../../utils/formatters';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export function PlantillasPage() {
  const navigate = useNavigate();
  const { esAdmin, esIngeniero, esOperador } = useAuth();
  const { showToast } = useToast();
  const puedeGestionar = esAdmin || esIngeniero;

  const [plantillas, setPlantillas] = useState([]);
  const [materiales, setMateriales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedPlantilla, setSelectedPlantilla] = useState(null);
  const [areaSimulada, setAreaSimulada] = useState(100);

  // Estados para Modal de Crear Plantilla
  const [isModalPlantillaOpen, setIsModalPlantillaOpen] = useState(false);
  const [nombreNuevaPlantilla, setNombreNuevaPlantilla] = useState('');
  const [descNuevaPlantilla, setDescNuevaPlantilla] = useState('');
  const [guardandoPlantilla, setGuardandoPlantilla] = useState(false);

  // Estados para Modal de Agregar Insumo a la Plantilla
  const [isModalInsumoOpen, setIsModalInsumoOpen] = useState(false);
  const [selectedMaterialId, setSelectedMaterialId] = useState('');
  const [cantidadPorM2, setCantidadPorM2] = useState('');
  const [precioUnitarioRef, setPrecioUnitarioRef] = useState('');
  const [guardandoInsumo, setGuardandoInsumo] = useState(false);

  const cargarDatos = async (idSeleccionar = null) => {
    try {
      setLoading(true);
      setError(null);
      const [plantData, matData] = await Promise.all([
        plantillasService.getAll(),
        materialesService.getAll().catch(() => []),
      ]);
      const listaPlant = Array.isArray(plantData) ? plantData : [];
      setPlantillas(listaPlant);
      setMateriales(Array.isArray(matData) ? matData : []);

      if (idSeleccionar) {
        const found = listaPlant.find((p) => p.id_plantilla === idSeleccionar);
        setSelectedPlantilla(found || listaPlant[0] || null);
      } else if (!selectedPlantilla && listaPlant.length > 0) {
        setSelectedPlantilla(listaPlant[0]);
      } else if (selectedPlantilla) {
        const refreshed = listaPlant.find((p) => p.id_plantilla === selectedPlantilla.id_plantilla);
        setSelectedPlantilla(refreshed || listaPlant[0] || null);
      }
    } catch (err) {
      setError(err.message || 'Error al cargar catálogo de plantillas');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargarDatos();
  }, []);

  // Crear Nueva Plantilla
  const handleCrearPlantilla = async (e) => {
    e.preventDefault();
    if (!nombreNuevaPlantilla.trim()) {
      showToast('El nombre de la plantilla es obligatorio.', 'error');
      return;
    }

    setGuardandoPlantilla(true);
    try {
      const nueva = await plantillasService.create({
        nombre: nombreNuevaPlantilla.trim(),
        descripcion: descNuevaPlantilla.trim(),
      });
      showToast(`Plantilla '${nueva.nombre}' creada con éxito. Ahora puedes asociarle materiales.`, 'success');
      setIsModalPlantillaOpen(false);
      setNombreNuevaPlantilla('');
      setDescNuevaPlantilla('');
      await cargarDatos(nueva.id_plantilla);
    } catch (err) {
      showToast(err.message || 'Error al crear la plantilla.', 'error');
    } finally {
      setGuardandoPlantilla(false);
    }
  };

  // Abrir Modal de Insumo con precio precargado
  const handleOpenAddInsumo = () => {
    if (!selectedPlantilla) return;
    const primerMat = materiales[0];
    setSelectedMaterialId(primerMat ? String(primerMat.id_material) : '');
    setCantidadPorM2('');
    setPrecioUnitarioRef(primerMat?.precio_material ? String(primerMat.precio_material) : '');
    setIsModalInsumoOpen(true);
  };

  // Al cambiar material en el select, actualizar precio sugerido
  const handleMaterialChange = (idMat) => {
    setSelectedMaterialId(idMat);
    const m = materiales.find((x) => String(x.id_material) === String(idMat));
    if (m && m.precio_material) {
      setPrecioUnitarioRef(String(m.precio_material));
    }
  };

  // Guardar Insumo en Plantilla
  const handleGuardarInsumo = async (e) => {
    e.preventDefault();
    if (!selectedMaterialId || !cantidadPorM2 || Number(cantidadPorM2) <= 0) {
      showToast('Selecciona un material y una dosificación válida por m² (> 0).', 'error');
      return;
    }

    setGuardandoInsumo(true);
    try {
      await plantillasService.addDetalle(selectedPlantilla.id_plantilla, {
        id_material: parseInt(selectedMaterialId),
        cantidad: Number(cantidadPorM2),
        precio_unitario: precioUnitarioRef ? Number(precioUnitarioRef) : undefined,
      });
      showToast('Insumo vinculado a la plantilla correctamente.', 'success');
      setIsModalInsumoOpen(false);
      await cargarDatos(selectedPlantilla.id_plantilla);
    } catch (err) {
      showToast(err.message || 'Error al vincular insumo a la plantilla.', 'error');
    } finally {
      setGuardandoInsumo(false);
    }
  };

  // Eliminar Insumo de Plantilla
  const handleEliminarInsumo = async (idDetalle, nombreInsumo) => {
    if (!window.confirm(`¿Seguro que deseas desvincular '${nombreInsumo}' de esta plantilla?`)) {
      return;
    }
    try {
      await plantillasService.deleteDetalle(selectedPlantilla.id_plantilla, idDetalle);
      showToast('Insumo removido de la fórmula.', 'info');
      await cargarDatos(selectedPlantilla.id_plantilla);
    } catch (err) {
      showToast(err.message || 'Error al eliminar insumo.', 'error');
    }
  };

  const detalles = selectedPlantilla?.detalles || [];
  const costoPorM2 = detalles.reduce((acc, curr) => acc + (Number(curr.subtotal) || 0), 0);
  const areaValida = Math.max(1, Number(areaSimulada) || 1);
  const costoTotalProyectado = costoPorM2 * areaValida;

  return (
    <div style={{ paddingBottom: '50px' }}>
      {/* BARRA SUPERIOR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            ESTRUCTURAS & CÁLCULOS / CATÁLOGO DE PLANTILLAS
          </div>
          <h1 className="cad-page-title">PLANTILLAS Y RENDIMIENTOS PARAMÉTRICOS (m²)</h1>
          <p className="cad-page-subtitle">
            Modelos matemáticos estandarizados (APU) para el cálculo automático y dosificación de insumos por metro cuadrado de obra.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          {puedeGestionar && (
            <button
              type="button"
              className="cad-btn cad-btn-primary"
              onClick={() => setIsModalPlantillaOpen(true)}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#166534' }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              <span>+ Nueva Plantilla</span>
            </button>
          )}

          <button
            type="button"
            className="cad-btn cad-btn-secondary"
            onClick={() => navigate('/presupuestos')}
            style={{ display: 'flex', alignItems: 'center', gap: '8px' }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="12" y1="18" x2="12" y2="12" />
              <line x1="9" y1="15" x2="15" y2="15" />
            </svg>
            <span>Ir a Presupuestos</span>
          </button>
        </div>
      </div>

      {error && (
        <div
          style={{
            background: '#fee2e2',
            color: '#b91c1c',
            padding: '12px 16px',
            borderRadius: '8px',
            marginBottom: '16px',
            fontSize: '13px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div style={{ textAlign: 'center', padding: '60px', color: '#64748b' }}>
          Cargando catálogo paramétrico de plantillas...
        </div>
      ) : (
        <>
          {/* CUADRÍCULA DE PLANTILLAS */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
            {plantillas.map((pl) => {
              const isSelected = selectedPlantilla?.id_plantilla === pl.id_plantilla;
              const subtotalPlantilla = (pl.detalles || []).reduce((acc, curr) => acc + (Number(curr.subtotal) || 0), 0);

              return (
                <div
                  key={pl.id_plantilla}
                  className="cad-panel"
                  style={{
                    padding: '20px',
                    cursor: 'pointer',
                    border: isSelected ? '2px solid #166534' : '1px solid #cbd5e1',
                    background: isSelected ? '#f0fdf4' : '#ffffff',
                    boxShadow: isSelected ? '0 4px 12px rgba(22, 101, 52, 0.12)' : 'none',
                    transition: 'all 200ms ease',
                    position: 'relative',
                  }}
                  onClick={() => setSelectedPlantilla(pl)}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                    <span
                      style={{
                        background: isSelected ? '#166534' : '#f1f5f9',
                        color: isSelected ? '#ffffff' : '#475569',
                        fontSize: '11px',
                        fontWeight: 700,
                        padding: '3px 8px',
                        borderRadius: '4px',
                        fontFamily: 'monospace',
                      }}
                    >
                      PLANTILLA #{pl.id_plantilla}
                    </span>

                    {isSelected ? (
                      <span
                        style={{
                          background: '#dcfce7',
                          color: '#166534',
                          fontSize: '11px',
                          fontWeight: 800,
                          padding: '2px 8px',
                          borderRadius: '12px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px',
                        }}
                      >
                        ✓ SELECCIONADA
                      </span>
                    ) : (
                      <span style={{ fontSize: '11.5px', color: '#0284c7', fontWeight: 600 }}>
                        Clic para ver fórmula
                      </span>
                    )}
                  </div>

                  <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#0f172a', margin: '0 0 6px 0' }}>
                    {pl.nombre}
                  </h3>
                  <p style={{ fontSize: '12.5px', color: '#64748b', margin: '0 0 14px 0', lineHeight: 1.5 }}>
                    {pl.descripcion || 'Estimación paramétrica estandarizada para cubicación por m².'}
                  </p>

                  <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '12px', color: '#64748b' }}>
                      Insumos: <strong>{pl.detalles?.length || 0} materiales</strong>
                    </span>
                    <span style={{ fontSize: '13px', fontWeight: 800, color: '#166534' }}>
                      {formatCOP(subtotalPlantilla)} / m²
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* DETALLE Y SIMULADOR DE LA PLANTILLA SELECCIONADA */}
          {selectedPlantilla && (
            <div
              className="cad-panel"
              style={{
                marginTop: '28px',
                padding: '26px',
                borderTop: '4px solid #166534',
                background: '#ffffff',
              }}
            >
              {/* ENCABEZADO DEL DETALLE */}
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  flexWrap: 'wrap',
                  gap: '16px',
                  marginBottom: '20px',
                  borderBottom: '1px solid #e2e8f0',
                  paddingBottom: '16px',
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
                    <span
                      style={{
                        background: '#166534',
                        color: '#ffffff',
                        fontSize: '11px',
                        fontWeight: 800,
                        padding: '3px 8px',
                        borderRadius: '4px',
                        fontFamily: 'monospace',
                      }}
                    >
                      PLANTILLA #{selectedPlantilla.id_plantilla}
                    </span>
                    <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                      {selectedPlantilla.nombre}
                    </h2>
                  </div>
                  <p style={{ fontSize: '13px', color: '#64748b', margin: 0 }}>
                    {selectedPlantilla.descripcion}
                  </p>
                </div>

                <div style={{ display: 'flex', gap: '14px', alignItems: 'center' }}>
                  {puedeGestionar && (
                    <button
                      type="button"
                      className="cad-btn cad-btn-secondary"
                      onClick={handleOpenAddInsumo}
                      style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
                    >
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <line x1="12" y1="5" x2="12" y2="19" />
                        <line x1="5" y1="12" x2="19" y2="12" />
                      </svg>
                      <span>+ Agregar Insumo</span>
                    </button>
                  )}

                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>
                      Costo Base Calibrado
                    </div>
                    <div style={{ fontSize: '22px', fontWeight: 900, color: '#166534' }}>
                      {formatCOP(costoPorM2)} <span style={{ fontSize: '13px', fontWeight: 600 }}>/ m²</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* SIMULADOR DE METRAJE INTERACTIVO */}
              <div
                style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                  padding: '18px 20px',
                  marginBottom: '24px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
                    <label style={{ fontSize: '13px', fontWeight: 800, color: '#1e293b' }}>
                      ⚡ SIMULADOR EN VIVO — ÁREA A CUBICAR (m²):
                    </label>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <input
                        type="number"
                        min="1"
                        step="1"
                        value={areaSimulada}
                        onChange={(e) => setAreaSimulada(Math.max(1, Number(e.target.value) || 1))}
                        style={{
                          width: '110px',
                          padding: '7px 10px',
                          fontSize: '14px',
                          fontWeight: 700,
                          borderRadius: '6px',
                          border: '2px solid #166534',
                          textAlign: 'center',
                          color: '#0f172a',
                        }}
                      />
                      <span style={{ fontSize: '13px', fontWeight: 700, color: '#475569' }}>m²</span>
                    </div>

                    {/* BOTONES DE METRAJE RÁPIDO */}
                    <div style={{ display: 'flex', gap: '6px' }}>
                      {[50, 100, 150, 200, 300].map((m2) => (
                        <button
                          key={m2}
                          type="button"
                          onClick={() => setAreaSimulada(m2)}
                          style={{
                            background: areaSimulada === m2 ? '#166534' : '#e2e8f0',
                            color: areaSimulada === m2 ? '#ffffff' : '#334155',
                            border: 'none',
                            padding: '4px 9px',
                            borderRadius: '4px',
                            fontSize: '11.5px',
                            fontWeight: 700,
                            cursor: 'pointer',
                          }}
                        >
                          {m2} m²
                        </button>
                      ))}
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                    <div style={{ textAlign: 'right' }}>
                      <span style={{ display: 'block', fontSize: '11px', color: '#64748b', fontWeight: 700 }}>
                        COSTO ESTIMADO ({areaValida} m²):
                      </span>
                      <strong style={{ fontSize: '18px', color: '#0f172a' }}>
                        {formatCOP(costoTotalProyectado)}
                      </strong>
                    </div>

                    <button
                      type="button"
                      className="cad-btn cad-btn-primary"
                      onClick={() => navigate('/presupuestos')}
                      style={{ fontSize: '12.5px', padding: '8px 14px' }}
                    >
                      Aplicar en Presupuesto →
                    </button>
                  </div>
                </div>
              </div>

              {/* TABLA DE FÓRMULA / DESGLOSE DE MATERIALES */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h4 style={{ fontSize: '14px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                  📋 FÓRMULA TÉCNICA Y CONSUMO DE MATERIALES ({detalles.length} INSUMOS ASOCIADOS)
                </h4>
                {puedeGestionar && (
                  <span style={{ fontSize: '12px', color: '#64748b' }}>
                    Puedes agregar más materiales usando el botón superior
                  </span>
                )}
              </div>

              {detalles.length === 0 ? (
                <div style={{ padding: '30px', textAlign: 'center', background: '#f8fafc', borderRadius: '6px', color: '#64748b' }}>
                  Esta plantilla aún no tiene insumos vinculados. Haz clic en <strong>+ Agregar Insumo</strong> para definir la dosificación técnica.
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="cad-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ background: '#f8fafc', borderBottom: '2px solid #cbd5e1' }}>
                        <th style={{ padding: '10px 14px', textAlign: 'left', fontSize: '11.5px', fontWeight: 800, color: '#475569' }}>
                          #
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'left', fontSize: '11.5px', fontWeight: 800, color: '#475569' }}>
                          MATERIAL / INSUMO
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'center', fontSize: '11.5px', fontWeight: 800, color: '#475569' }}>
                          UNIDAD
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'right', fontSize: '11.5px', fontWeight: 800, color: '#475569' }}>
                          CONSUMO POR 1 m²
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'right', fontSize: '11.5px', fontWeight: 800, color: '#166534', background: '#f0fdf4' }}>
                          CANTIDAD TOTAL ({areaValida} m²)
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'right', fontSize: '11.5px', fontWeight: 800, color: '#475569' }}>
                          PRECIO UNITARIO
                        </th>
                        <th style={{ padding: '10px 14px', textAlign: 'right', fontSize: '11.5px', fontWeight: 800, color: '#0f172a' }}>
                          SUBTOTAL PROYECTADO
                        </th>
                        {puedeGestionar && (
                          <th style={{ padding: '10px 14px', textAlign: 'center', fontSize: '11.5px', fontWeight: 800, color: '#b91c1c' }}>
                            ACCIÓN
                          </th>
                        )}
                      </tr>
                    </thead>
                    <tbody>
                      {detalles.map((det, index) => {
                        const cantM2 = Number(det.cantidad_por_m2) || 0;
                        const cantTotal = cantM2 * areaValida;
                        const precioU = Number(det.precio_unitario) || 0;
                        const subtotalItem = cantTotal * precioU;

                        return (
                          <tr
                            key={det.id_detalle_plantilla || index}
                            style={{
                              borderBottom: '1px solid #e2e8f0',
                              background: index % 2 === 0 ? '#ffffff' : '#f8fafc',
                            }}
                          >
                            <td style={{ padding: '12px 14px', fontSize: '12px', color: '#64748b', fontWeight: 700 }}>
                              {index + 1}
                            </td>
                            <td style={{ padding: '12px 14px', fontSize: '13px', fontWeight: 700, color: '#0f172a' }}>
                              {det.material_nombre || `Insumo ID #${det.id_material}`}
                            </td>
                            <td style={{ padding: '12px 14px', textAlign: 'center' }}>
                              <span
                                style={{
                                  background: '#f1f5f9',
                                  color: '#475569',
                                  fontSize: '11px',
                                  fontWeight: 700,
                                  padding: '2px 8px',
                                  borderRadius: '4px',
                                  fontFamily: 'monospace',
                                }}
                              >
                                {det.unidad_medida || 'UNIDAD'}
                              </span>
                            </td>
                            <td style={{ padding: '12px 14px', textAlign: 'right', fontSize: '13px', color: '#475569', fontFamily: 'monospace' }}>
                              {cantM2.toFixed(4)}
                            </td>
                            <td
                              style={{
                                padding: '12px 14px',
                                textAlign: 'right',
                                fontSize: '13.5px',
                                fontWeight: 800,
                                color: '#166534',
                                background: '#f0fdf4',
                                fontFamily: 'monospace',
                              }}
                            >
                              {cantTotal.toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                            </td>
                            <td style={{ padding: '12px 14px', textAlign: 'right', fontSize: '13px', color: '#64748b' }}>
                              {formatCOP(precioU)}
                            </td>
                            <td style={{ padding: '12px 14px', textAlign: 'right', fontSize: '13.5px', fontWeight: 800, color: '#0f172a' }}>
                              {formatCOP(subtotalItem)}
                            </td>
                            {puedeGestionar && (
                              <td style={{ padding: '12px 14px', textAlign: 'center' }}>
                                <button
                                  type="button"
                                  onClick={() => handleEliminarInsumo(det.id_detalle_plantilla, det.material_nombre)}
                                  title="Quitar de la fórmula"
                                  style={{
                                    background: 'none',
                                    border: 'none',
                                    color: '#ef4444',
                                    cursor: 'pointer',
                                    padding: '4px',
                                  }}
                                >
                                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <polyline points="3 6 5 6 21 6" />
                                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                                  </svg>
                                </button>
                              </td>
                            )}
                          </tr>
                        );
                      })}
                    </tbody>
                    <tfoot>
                      <tr style={{ background: '#f1f5f9', borderTop: '2px solid #cbd5e1' }}>
                        <td colSpan={4} style={{ padding: '12px 14px', fontSize: '13px', fontWeight: 800, color: '#0f172a' }}>
                          TOTAL ESTIMADO DE LA PARTIDA ({areaValida} m²):
                        </td>
                        <td colSpan={puedeGestionar ? 4 : 3} style={{ padding: '12px 14px', textAlign: 'right', fontSize: '16px', fontWeight: 900, color: '#166534' }}>
                          {formatCOP(costoTotalProyectado)} COP
                        </td>
                      </tr>
                    </tfoot>
                  </table>
                </div>
              )}
            </div>
          )}
        </>
      )}

      {/* MODAL CREAR NUEVA PLANTILLA */}
      {isModalPlantillaOpen && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '16px' }}>
          <div className="cad-panel" style={{ width: '480px', maxWidth: '100%', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                CREAR NUEVA PLANTILLA PARAMÉTRICA (m²)
              </h3>
              <button
                type="button"
                onClick={() => setIsModalPlantillaOpen(false)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748b' }}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            <form onSubmit={handleCrearPlantilla}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  NOMBRE DE LA PLANTILLA *
                </label>
                <input
                  type="text"
                  value={nombreNuevaPlantilla}
                  onChange={(e) => setNombreNuevaPlantilla(e.target.value)}
                  placeholder="Ej: Pisos y Enchapes en Porcelanato (por m²)"
                  required
                  maxLength={150}
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  DESCRIPCIÓN TÉCNICA
                </label>
                <textarea
                  rows={3}
                  value={descNuevaPlantilla}
                  onChange={(e) => setDescNuevaPlantilla(e.target.value)}
                  placeholder="Descripción de la partida, especificación técnica de la dosificación..."
                  maxLength={500}
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box', resize: 'vertical' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => setIsModalPlantillaOpen(false)}
                  className="cad-btn cad-btn-secondary"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={guardandoPlantilla}
                  className="cad-btn cad-btn-primary"
                  style={{ background: '#166534' }}
                >
                  {guardandoPlantilla ? 'Creando...' : 'Crear Plantilla'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL VINCULAR INSUMO A PLANTILLA */}
      {isModalInsumoOpen && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '16px' }}>
          <div className="cad-panel" style={{ width: '480px', maxWidth: '100%', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                AGREGAR INSUMO A LA FÓRMULA ({selectedPlantilla?.nombre})
              </h3>
              <button
                type="button"
                onClick={() => setIsModalInsumoOpen(false)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748b' }}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            <form onSubmit={handleGuardarInsumo}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  MATERIAL DEL CATÁLOGO *
                </label>
                <select
                  value={selectedMaterialId}
                  onChange={(e) => handleMaterialChange(e.target.value)}
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px' }}
                >
                  <option value="">Selecciona material...</option>
                  {materiales.map((m) => (
                    <option key={m.id_material} value={m.id_material}>
                      {m.nombre} ({m.unidad_medida}) — Ref: {formatCOP(m.precio_material)}
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  DOSIFICACIÓN / CONSUMO POR CADA 1 m² *
                </label>
                <input
                  type="number"
                  step="0.0001"
                  min="0.0001"
                  value={cantidadPorM2}
                  onChange={(e) => setCantidadPorM2(e.target.value)}
                  placeholder="Ej: 0.8 para bolsas, 1.2 para varillas..."
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
                <span style={{ fontSize: '11px', color: '#64748b', marginTop: '4px', display: 'block' }}>
                  Define cuánto de este material se gasta exactamente en 1 metro cuadrado.
                </span>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '6px' }}>
                  PRECIO UNITARIO DE REFERENCIA (COP)
                </label>
                <input
                  type="number"
                  step="0.01"
                  value={precioUnitarioRef}
                  onChange={(e) => setPrecioUnitarioRef(e.target.value)}
                  placeholder="Opcional: toma el precio actual del catálogo"
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => setIsModalInsumoOpen(false)}
                  className="cad-btn cad-btn-secondary"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={guardandoInsumo}
                  className="cad-btn cad-btn-primary"
                  style={{ background: '#166534' }}
                >
                  {guardandoInsumo ? 'Guardando...' : 'Vincular a la Fórmula'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default PlantillasPage;
