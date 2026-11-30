import { useState, useEffect } from 'react';
import { proyectosService, materialesService, presupuestosService, plantillasService } from '../../services/api';
import { formatCOP } from '../../utils/formatters';
import { exportToCSV, exportToExcel } from '../../utils/exportUtils';
import { InsumoCombobox } from '../../components/InsumoCombobox';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { CadDialog } from '../../components/CadDialog';

export function PresupuestosPage() {
  const { puedeGestionar, esAdmin } = useAuth();
  const { showToast } = useToast();
  const [proyectos, setProyectos] = useState([]);
  const [materiales, setMateriales] = useState([]);
  const [_plantillas, setPlantillas] = useState([]);
  const [selectedProyectoId, setSelectedProyectoId] = useState('');
  const [presupuestosProyecto, setPresupuestosProyecto] = useState([]);
  const [categoria, setCategoria] = useState('Estructuras y Cimentación');
  const [detalles, setDetalles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  // Diálogo CAD elegante (reemplazo de alert/confirm/prompt)
  const [cadDialog, setCadDialog] = useState({
    isOpen: false,
    title: '',
    message: '',
    type: 'confirm',
    placeholder: '',
    defaultValue: '',
    confirmText: 'Confirmar',
    cancelText: 'Cancelar',
    onConfirm: () => {},
  });

  // Asistente paramétrico de cálculo por m2 (Multi-obra y matriz técnica)
  const [modalCalculoOpen, setModalCalculoOpen] = useState(false);
  const [calcTipoObra, setCalcTipoObra] = useState('vivienda');
  const [calcArea, setCalcArea] = useState('100');
  const [calcNivelAcabado, setCalcNivelAcabado] = useState('estandar');
  const [calcDesperdicio, setCalcDesperdicio] = useState(5);
  const [calcCalculando, setCalcCalculando] = useState(false);
  const [calcResultado, setCalcResultado] = useState(null);
  const [calcSeleccionados, setCalcSeleccionados] = useState({});
  const [calcError, setCalcError] = useState(null);
  const [asistenteMensaje, setAsistenteMensaje] = useState(null);

  // Modal para versiones históricas
  const [modalVersiones, setModalVersiones] = useState(null);
  const [versionesList, setVersionesList] = useState([]);
  const [loadingVersiones, setLoadingVersiones] = useState(false);

  useEffect(() => {
    async function inicializar() {
      try {
        setLoading(true);
        const [proyData, matData, plantData] = await Promise.all([
          proyectosService.getAll(),
          materialesService.getAll(),
          plantillasService.getAll().catch(() => []),
        ]);
        setProyectos(proyData);
        setMateriales(matData);
        setPlantillas(plantData);

        if (proyData.length > 0) {
          setSelectedProyectoId(proyData[0].id_proyecto);
          if (proyData[0].area_m2) {
            setCalcArea(String(proyData[0].area_m2));
          }
        }

        // Fila inicial de detalle si hay materiales
        if (matData.length > 0) {
          setDetalles([
            {
              id_material: matData[0].id_material,
              nombre: matData[0].nombre,
              cantidad: 10,
              precio_unitario: matData[0].precio_material || 85000,
              proveedor: 'Catálogo Base',
              url_referencia: null,
            },
          ]);
        }
      } catch (err) {
        setError(err.message || 'Error cargando datos');
      } finally {
        setLoading(false);
      }
    }
    inicializar();
  }, []);

  // Cargar presupuestos cuando cambia el proyecto seleccionado
  useEffect(() => {
    if (!selectedProyectoId) return;
    async function cargarPresupuestos() {
      try {
        const data = await presupuestosService.getByProyecto(selectedProyectoId);
        setPresupuestosProyecto(data);
        const selProy = proyectos.find((p) => p.id_proyecto === Number(selectedProyectoId));
        if (selProy && selProy.area_m2) {
          setCalcArea(String(selProy.area_m2));
        }
      } catch {
        setPresupuestosProyecto([]);
      }
    }
    cargarPresupuestos();
  }, [selectedProyectoId, proyectos]);

  const ejecutarCalculoParametrico = async (
    tipo = calcTipoObra,
    area = calcArea,
    nivel = calcNivelAcabado,
    desp = calcDesperdicio
  ) => {
    const areaNum = Number(area);
    if (!areaNum || areaNum <= 0) {
      setCalcResultado(null);
      return;
    }
    try {
      setCalcCalculando(true);
      setCalcError(null);
      const res = await presupuestosService.calcularMateriales({
        area_m2: areaNum,
        tipo_obra: tipo,
        nivel_acabado: nivel,
        desperdicio_pct: Number(desp) || 5,
        id_proyecto: selectedProyectoId ? Number(selectedProyectoId) : undefined,
      });
      setCalcResultado(res);
      // Por defecto todos los insumos calculados quedan seleccionados
      const initialMap = {};
      (res.materiales || []).forEach((m, idx) => {
        const key = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
        initialMap[key] = true;
      });
      setCalcSeleccionados(initialMap);
    } catch (err) {
      setCalcError(err.message || 'Error al calcular materiales por m²');
    } finally {
      setCalcCalculando(false);
    }
  };

  const handleAbrirModalCalculo = () => {
    const proyActual = proyectos.find((p) => String(p.id_proyecto) === String(selectedProyectoId));
    const areaInicial = proyActual?.area_m2 ? String(proyActual.area_m2) : (calcArea || '100');
    setCalcArea(areaInicial);
    setModalCalculoOpen(true);
    ejecutarCalculoParametrico(calcTipoObra, areaInicial, calcNivelAcabado, calcDesperdicio);
  };

  const handleAumentarArea = (delta) => {
    const actual = Number(calcArea) || 0;
    const nuevo = Math.max(1, actual + delta);
    setCalcArea(String(nuevo));
    ejecutarCalculoParametrico(calcTipoObra, nuevo, calcNivelAcabado, calcDesperdicio);
  };

  const handleCambiarTipoObra = (nuevoTipo) => {
    setCalcTipoObra(nuevoTipo);
    ejecutarCalculoParametrico(nuevoTipo, calcArea, calcNivelAcabado, calcDesperdicio);
  };

  const handleCambiarNivelAcabado = (nuevoNivel) => {
    setCalcNivelAcabado(nuevoNivel);
    ejecutarCalculoParametrico(calcTipoObra, calcArea, nuevoNivel, calcDesperdicio);
  };

  const handleToggleItem = (key) => {
    setCalcSeleccionados((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const handleToggleEtapa = (etapaMats) => {
    const allSelected = etapaMats.every((m, idx) => {
      const k = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
      return !!calcSeleccionados[k];
    });
    setCalcSeleccionados((prev) => {
      const next = { ...prev };
      etapaMats.forEach((m, idx) => {
        const k = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
        next[k] = !allSelected;
      });
      return next;
    });
  };

  const handleAplicarCalculoAlPresupuesto = () => {
    if (!calcResultado || !calcResultado.materiales) return;
    const itemsParaAplicar = calcResultado.materiales.filter((m, idx) => {
      const key = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
      return !!calcSeleccionados[key];
    });

    if (itemsParaAplicar.length === 0) {
      alert('Debes seleccionar al menos un insumo para aplicar al presupuesto.');
      return;
    }

    setDetalles(
      itemsParaAplicar.map((m) => ({
        id_material: m.id_material,
        nombre: m.nombre,
        cantidad: Math.ceil(m.cantidad_sugerida),
        precio_unitario: m.precio_unitario,
        proveedor: 'Catálogo Base',
        url_referencia: null,
      }))
    );

    const nombresObras = {
      vivienda: 'Vivienda Obra Nueva',
      bodega_industrial: 'Bodega Industrial / Pavimentación',
      edificio: 'Edificio Estructura Aporticada',
      remodelacion: 'Remodelación y Acabados',
    };
    setCategoria(nombresObras[calcTipoObra] || 'Presupuesto Calculado por m²');
    setAsistenteMensaje(
      `Se aplicaron ${itemsParaAplicar.length} partidas al presupuesto (${calcArea} m² en ${nombresObras[calcTipoObra] || calcTipoObra}).`
    );
    setModalCalculoOpen(false);
  };

  const handleAddFila = () => {
    if (materiales.length === 0) return;
    const primerMat = materiales[0];
    setDetalles((prev) => [
      ...prev,
      {
        id_material: primerMat.id_material,
        nombre: primerMat.nombre,
        cantidad: 1,
        precio_unitario: primerMat.precio_material || 0,
        proveedor: 'Catálogo Base',
        url_referencia: null,
      },
    ]);
  };

  const handleRemoveFila = (index) => {
    setDetalles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleDetalleChange = (index, field, value) => {
    setDetalles((prev) => {
      const nuevo = [...prev];
      if (field === 'combobox') {
        nuevo[index] = {
          ...nuevo[index],
          id_material: value.id_material,
          nombre: value.nombre,
          precio_unitario: value.precio_unitario,
          proveedor: value.proveedor || 'Catálogo Base',
          url_referencia: value.url_referencia || null,
        };
      } else if (field === 'id_material') {
        const mat = materiales.find((m) => m.id_material === Number(value));
        nuevo[index] = {
          ...nuevo[index],
          id_material: Number(value),
          nombre: mat ? mat.nombre : nuevo[index].nombre,
          precio_unitario: mat ? mat.precio_material : nuevo[index].precio_unitario,
        };
      } else {
        nuevo[index] = {
          ...nuevo[index],
          [field]: value,
        };
      }
      return nuevo;
    });
  };

  const calcularSubtotalFila = (d) => {
    const cant = Number(d.cantidad) || 0;
    const precio = Number(d.precio_unitario) || 0;
    return cant * precio;
  };

  const montoTotal = detalles.reduce((acc, d) => acc + calcularSubtotalFila(d), 0);

  const handleGuardarPresupuesto = async (e) => {
    e.preventDefault();
    if (!selectedProyectoId) {
      showToast('Selecciona un proyecto para el presupuesto.', 'error');
      return;
    }
    if (detalles.length === 0) {
      showToast('Debes agregar al menos una partida/material.', 'error');
      return;
    }

    setSaving(true);
    try {
      // 1. Crear el presupuesto
      const nuevoPresupuesto = await presupuestosService.create(selectedProyectoId, {
        categoria,
        monto_total: montoTotal.toFixed(2),
        estado: 'borrador',
      });

      // 2. Agregar los detalles
      for (const d of detalles) {
        await presupuestosService.addDetalle(nuevoPresupuesto.id_presupuesto, {
          id_material: d.id_material,
          cantidad: Number(d.cantidad).toFixed(2),
          precio_unitario: Number(d.precio_unitario).toFixed(2),
          subtotal: calcularSubtotalFila(d).toFixed(2),
          proveedor: d.proveedor || 'Catálogo Base',
          url_referencia: d.url_referencia || null,
        });
      }

      // 3. Generar automáticamente versión inicial auditada en el Historial
      try {
        await presupuestosService.crearVersion(
          nuevoPresupuesto.id_presupuesto,
          'Línea base inicial del presupuesto'
        );
      } catch (errVer) {
        console.warn('Nota: no se pudo auto-generar versión inicial:', errVer);
      }

      showToast('¡Presupuesto guardado exitosamente!', 'success');
      // Recargar lista de presupuestos
      const updated = await presupuestosService.getByProyecto(selectedProyectoId);
      setPresupuestosProyecto(updated);
    } catch (err) {
      showToast(`Error al guardar presupuesto: ${err.message}`, 'error');
    } finally {
      setSaving(false);
    }
  };

  const ejecutarCambioEstado = async (idPresupuesto, nuevoEstado, motivoRechazo = '') => {
    try {
      await presupuestosService.actualizarEstado(idPresupuesto, nuevoEstado, motivoRechazo);

      // Si se aprueba, registrar automáticamente versión de congelamiento auditada
      if (nuevoEstado === 'aprobado') {
        try {
          await presupuestosService.crearVersion(
            idPresupuesto,
            'Versión congelada tras aprobación técnica del presupuesto'
          );
        } catch (errVer) {
          console.warn('Nota: no se pudo auto-generar versión tras aprobación:', errVer);
        }
      }

      showToast(`Presupuesto actualizado a estado: ${nuevoEstado}`, 'success');
      const updated = await presupuestosService.getByProyecto(selectedProyectoId);
      setPresupuestosProyecto(updated);
    } catch (err) {
      showToast(`Error al actualizar estado del presupuesto: ${err.message}`, 'error');
    }
  };

  const handleCambiarEstado = (idPresupuesto, nuevoEstado) => {
    if (nuevoEstado === 'rechazado') {
      setCadDialog({
        isOpen: true,
        title: 'RECHAZAR PRESUPUESTO',
        message: 'Por favor ingresa el motivo técnico o comercial del rechazo del presupuesto:',
        type: 'prompt',
        placeholder: 'Ej: Costos exceden presupuesto asignado por el cliente...',
        defaultValue: '',
        confirmText: 'Rechazar Presupuesto',
        cancelText: 'Cancelar',
        onConfirm: (motivo) => {
          if (!motivo || !motivo.trim()) {
            showToast('El motivo de rechazo es obligatorio.', 'error');
            return;
          }
          setCadDialog((prev) => ({ ...prev, isOpen: false }));
          ejecutarCambioEstado(idPresupuesto, nuevoEstado, motivo.trim());
        },
        onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
      });
    } else {
      setCadDialog({
        isOpen: true,
        title: 'CONFIRMAR CAMBIO DE ESTADO',
        message: `¿Confirmas el cambio de estado del presupuesto a "${nuevoEstado.toUpperCase()}"?`,
        type: 'confirm',
        confirmText: 'Confirmar',
        cancelText: 'Cancelar',
        onConfirm: () => {
          setCadDialog((prev) => ({ ...prev, isOpen: false }));
          ejecutarCambioEstado(idPresupuesto, nuevoEstado);
        },
        onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
      });
    }
  };

  const handleCrearVersion = (idPresupuesto) => {
    setCadDialog({
      isOpen: true,
      title: 'CREAR INSTANTÁNEA DE AUDITORÍA',
      message: 'Ingresa el motivo del versionado para congelar una instantánea histórica en la base de datos:',
      type: 'prompt',
      placeholder: 'Ej: Actualización de precios de insumos por mercado...',
      defaultValue: 'Versión auditada generada por el usuario',
      confirmText: 'Guardar Versión',
      cancelText: 'Cancelar',
      onConfirm: async (motivo) => {
        setCadDialog((prev) => ({ ...prev, isOpen: false }));
        try {
          await presupuestosService.crearVersion(
            idPresupuesto,
            (motivo && motivo.trim()) || 'Versión generada por el usuario'
          );
          showToast('¡Versión histórica generada exitosamente!', 'success');
        } catch (err) {
          showToast(`Error al crear versión: ${err.message}`, 'error');
        }
      },
      onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
    });
  };

  const handleVerVersiones = async (idPresupuesto) => {
    setModalVersiones(idPresupuesto);
    setLoadingVersiones(true);
    try {
      const data = await presupuestosService.getVersiones(idPresupuesto);
      setVersionesList(data);
    } catch (err) {
      showToast(`Error al consultar versiones: ${err.message}`, 'error');
    } finally {
      setLoadingVersiones(false);
    }
  };

  const handleExportarPartidasExcel = () => {
    if (detalles.length === 0) {
      showToast('No hay partidas cargadas para exportar.', 'error');
      return;
    }
    const headers = [
      'Insumo / Material',
      'Cantidad',
      'Precio Unitario (COP)',
      'Subtotal (COP)',
      'Proveedor / Tienda',
    ];
    const rows = detalles.map((d) => {
      const mat = materiales.find((m) => m.id_material === Number(d.id_material));
      const subtotal = calcularSubtotalFila(d);
      return [
        d.nombre || (mat ? mat.nombre : `Material #${d.id_material}`),
        Number(d.cantidad),
        Number(d.precio_unitario),
        Number(subtotal),
        d.proveedor || 'Catálogo Base',
      ];
    });
    const proyNombre = proyectos.find((p) => String(p.id_proyecto) === String(selectedProyectoId))?.nombre || 'Proyecto';
    exportToExcel(
      `Presupuesto_${proyNombre.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}`,
      `PRESUPUESTO ESTIMADO DE OBRA — ${proyNombre}`,
      headers,
      rows,
      montoTotal
    );
    showToast('¡Presupuesto exportado a Excel exitosamente!', 'success');
  };

  const handleExportarPartidasCSV = () => {
    if (detalles.length === 0) {
      showToast('No hay partidas cargadas para exportar.', 'error');
      return;
    }
    const headers = [
      'Insumo / Material',
      'Proveedor / Tienda',
      'Cantidad',
      'Precio Unitario (COP)',
      'Subtotal (COP)',
    ];
    const rows = detalles.map((d) => {
      const mat = materiales.find((m) => m.id_material === Number(d.id_material));
      const subtotal = calcularSubtotalFila(d);
      return [
        d.nombre || (mat ? mat.nombre : `Material #${d.id_material}`),
        d.proveedor || 'Catálogo Base',
        Number(d.cantidad).toFixed(2),
        Number(d.precio_unitario).toFixed(2),
        subtotal.toFixed(2),
      ];
    });
    const proyNombre = proyectos.find((p) => String(p.id_proyecto) === String(selectedProyectoId))?.nombre || 'Proyecto';
    exportToCSV(`Partidas_${proyNombre.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}`, headers, rows);
    showToast('¡Archivo CSV exportado exitosamente!', 'success');
  };

  const handleExportarListaPresupuestosExcel = () => {
    if (presupuestosProyecto.length === 0) {
      showToast('No hay presupuestos para exportar en este proyecto.', 'error');
      return;
    }
    const headers = ['ID Presupuesto', 'Categoría / Etapa', 'Monto Total (COP)', 'Estado', 'Fecha Creación'];
    const rows = presupuestosProyecto.map((p) => [
      `#${p.id_presupuesto}`,
      p.categoria || '',
      Number(p.monto_total || 0),
      p.estado || '',
      p.fecha_creacion ? new Date(p.fecha_creacion).toLocaleDateString('es-ES') : 'Reciente',
    ]);
    const totalSuma = presupuestosProyecto.reduce((acc, p) => acc + Number(p.monto_total || 0), 0);
    const proyNombre = proyectos.find((p) => String(p.id_proyecto) === String(selectedProyectoId))?.nombre || 'Proyecto';
    exportToExcel(
      `Presupuestos_${proyNombre.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}`,
      `CONSOLIDADO DE PRESUPUESTOS — ${proyNombre.toUpperCase()}`,
      headers,
      rows,
      totalSuma
    );
    showToast('¡Consolidado exportado a Excel exitosamente!', 'success');
  };

  const handleExportarListaPresupuestosCSV = () => {
    if (presupuestosProyecto.length === 0) {
      showToast('No hay presupuestos para exportar en este proyecto.', 'error');
      return;
    }
    const headers = ['ID Presupuesto', 'Categoría / Etapa', 'Monto Total (COP)', 'Estado', 'Fecha Creación'];
    const rows = presupuestosProyecto.map((p) => [
      `#${p.id_presupuesto}`,
      p.categoria || '',
      Number(p.monto_total || 0).toFixed(2),
      p.estado || '',
      p.fecha_creacion || '',
    ]);
    const proyNombre = proyectos.find((p) => String(p.id_proyecto) === String(selectedProyectoId))?.nombre || 'Proyecto';
    exportToCSV(`Presupuestos_${proyNombre.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}`, headers, rows);
    showToast('¡Lista de presupuestos exportada a CSV exitosamente!', 'success');
  };

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADER SECTION */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            PRESUPUESTOS / ELABORACIÓN DE PRESUPUESTOS
          </div>
          <h1 className="cad-page-title">ELABORACIÓN DE PRESUPUESTOS</h1>
          <p className="cad-page-subtitle">
            Crea partidas, calcula montos en vivo y genera versiones auditables.
          </p>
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
            border: '1px solid #fecaca',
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
          Cargando catálogo y proyectos...
        </div>
      ) : (
        <>
          {/* BOX 1: NUEVO PRESUPUESTO DE OBRA (ADMIN E INGENIERO) O BANNER DE AUDITORÍA (OPERADOR) */}
          {puedeGestionar ? (
            <section className="cad-panel" style={{ padding: '24px', marginBottom: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '18px' }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#2D5A33' }}>
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="16" y1="13" x2="8" y2="13" />
                <line x1="16" y1="17" x2="8" y2="17" />
                <polyline points="10 9 9 9 8 9" />
              </svg>
              <h3 style={{ fontSize: '17px', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                Nuevo Presupuesto de Obra
              </h3>
            </div>

            <form onSubmit={handleGuardarPresupuesto}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', marginBottom: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '6px' }}>
                    Proyecto
                  </label>
                  <select
                    value={selectedProyectoId}
                    onChange={(e) => setSelectedProyectoId(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13.5px',
                      outline: 'none',
                      backgroundColor: '#ffffff',
                    }}
                    required
                  >
                    {proyectos.map((p) => (
                      <option key={p.id_proyecto} value={p.id_proyecto}>
                        {p.nombre} (Cliente: {p.cliente || 'Constructora H.R.'})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '6px' }}>
                    Categoría / Etapa
                  </label>
                  <select
                    value={categoria}
                    onChange={(e) => setCategoria(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13.5px',
                      outline: 'none',
                      backgroundColor: '#ffffff',
                    }}
                  >
                    <option value="Estructuras y Cimentación">Estructuras y Cimentación</option>
                    <option value="Mampostería y Muros">Mampostería y Muros</option>
                    <option value="Instalaciones Sanitarias">Instalaciones Sanitarias</option>
                    <option value="Instalaciones Eléctricas">Instalaciones Eléctricas</option>
                    <option value="Acabados y Pintura">Acabados y Pintura</option>
                    <option value="Presupuesto General">Presupuesto General</option>
                  </select>
                </div>
              </div>

              {/* ASISTENTE DE CÁLCULO POR ÁREA (M2) BANNER */}
              <div className="cad-assistant-banner">
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#D66928' }}>
                    <path d="M2 22l20-20" />
                    <path d="M6 18l2 2" />
                    <path d="M10 14l2 2" />
                    <path d="M14 10l2 2" />
                    <path d="M18 6l2 2" />
                  </svg>
                  <span style={{ fontSize: '13.5px', fontWeight: 600, color: '#334155' }}>
                    ¿Deseas calcular los materiales automáticamente a partir del área en m²?
                  </span>
                </div>
                <button
                  type="button"
                  onClick={handleAbrirModalCalculo}
                  className="cad-btn-accent"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', background: '#2D5A33', color: '#ffffff' }}
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                    <rect x="4" y="2" width="16" height="20" rx="2" />
                    <line x1="8" y1="6" x2="16" y2="6" />
                    <line x1="8" y1="10" x2="16" y2="10" />
                    <line x1="8" y1="14" x2="16" y2="14" />
                    <line x1="8" y1="18" x2="16" y2="18" />
                  </svg>
                  <span>Abrir Asistente por m²</span>
                </button>
              </div>

              {asistenteMensaje && (
                <div
                  style={{
                    background: '#E8F5EE',
                    color: '#2D5A33',
                    padding: '10px 14px',
                    borderRadius: '6px',
                    marginBottom: '16px',
                    border: '1px solid #C3E6D2',
                    fontSize: '12.5px',
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <span>✓ {asistenteMensaje}</span>
                  <button
                    type="button"
                    onClick={() => setAsistenteMensaje(null)}
                    style={{ background: 'none', border: 'none', color: '#2D5A33', cursor: 'pointer', fontSize: '14px', fontWeight: 700 }}
                  >
                    ×
                  </button>
                </div>
              )}

              {/* TABLA DE PARTIDAS Y MATERIALES */}
              <div className="cad-table-container" style={{ marginBottom: '18px' }}>
                <table className="cad-light-table">
                  <thead>
                    <tr>
                      <th style={{ width: '45%' }}>Material / Insumo</th>
                      <th style={{ width: '15%', textAlign: 'center' }}>Cantidad</th>
                      <th style={{ width: '20%', textAlign: 'right' }}>P. Unitario (COP)</th>
                      <th style={{ width: '15%', textAlign: 'right' }}>Subtotal (COP)</th>
                      <th style={{ width: '5%', textAlign: 'center' }}>Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detalles.map((d, index) => {
                      const subtotal = calcularSubtotalFila(d);
                      return (
                        <tr key={index}>
                          <td style={{ minWidth: '240px' }}>
                            <InsumoCombobox
                              value={d.id_material}
                              materiales={materiales}
                              selectedItem={d}
                              onSelect={(sel) => handleDetalleChange(index, 'combobox', sel)}
                            />
                            {d.proveedor && d.proveedor !== 'Catálogo Base' && (
                              <div
                                style={{
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '8px',
                                  marginTop: '5px',
                                  fontSize: '11px',
                                }}
                              >
                                <span
                                  style={{
                                    background: d.proveedor === 'Easy' ? '#fff7ed' : '#f1f5f9',
                                    color: d.proveedor === 'Easy' ? '#c2410c' : '#1e293b',
                                    border: `1px solid ${d.proveedor === 'Easy' ? '#ffedd5' : '#e2e8f0'}`,
                                    padding: '1px 6px',
                                    borderRadius: '4px',
                                    fontWeight: 700,
                                    letterSpacing: '0.02em',
                                  }}
                                >
                                  {d.proveedor}
                                </span>
                                {d.url_referencia && (
                                  <a
                                    href={d.url_referencia}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    style={{
                                      color: '#2D5A33',
                                      textDecoration: 'none',
                                      fontWeight: 600,
                                      display: 'inline-flex',
                                      alignItems: 'center',
                                      gap: '2px',
                                    }}
                                  >
                                    <span>Ver enlace</span>
                                    <span>↗</span>
                                  </a>
                                )}
                              </div>
                            )}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <input
                              type="number"
                              min="0.01"
                              step="any"
                              value={d.cantidad}
                              onChange={(e) => handleDetalleChange(index, 'cantidad', e.target.value)}
                              style={{
                                width: '80px',
                                padding: '6px 8px',
                                borderRadius: '6px',
                                border: '1px solid #cbd5e1',
                                fontSize: '13px',
                                textAlign: 'center',
                              }}
                            />
                          </td>
                          <td style={{ textAlign: 'right' }}>
                            <input
                              type="number"
                              min="0.00"
                              step="any"
                              value={d.precio_unitario}
                              onChange={(e) => handleDetalleChange(index, 'precio_unitario', e.target.value)}
                              style={{
                                width: '120px',
                                padding: '6px 8px',
                                borderRadius: '6px',
                                border: '1px solid #cbd5e1',
                                fontSize: '13px',
                                textAlign: 'right',
                                fontFamily: 'monospace',
                              }}
                            />
                          </td>
                          <td style={{ textAlign: 'right', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                            {formatCOP(subtotal)}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <button
                              type="button"
                              onClick={() => handleRemoveFila(index)}
                              style={{
                                background: 'none',
                                border: 'none',
                                color: '#ef4444',
                                cursor: 'pointer',
                                padding: '4px',
                                display: 'inline-flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                              }}
                              title="Eliminar partida"
                              aria-label="Eliminar partida"
                            >
                              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                <line x1="18" y1="6" x2="6" y2="18" />
                                <line x1="6" y1="6" x2="18" y2="18" />
                              </svg>
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* BARRA INFERIOR DE ACCIONES */}
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '16px',
                  paddingTop: '12px',
                  borderTop: '1px solid #e2e8f0',
                }}
              >
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                  <button type="button" onClick={handleAddFila} className="cad-btn-outline">
                    + Agregar Insumo
                  </button>
                  {detalles.length > 0 && (
                    <>
                      <button
                        type="button"
                        onClick={handleExportarPartidasExcel}
                        className="cad-btn-outline"
                        style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
                      >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                          <polyline points="14 2 14 8 20 8" />
                          <line x1="8" y1="13" x2="16" y2="13" />
                          <line x1="8" y1="17" x2="16" y2="17" />
                        </svg>
                        <span>Exportar Excel (.xls)</span>
                      </button>
                      <button type="button" onClick={handleExportarPartidasCSV} className="cad-btn-outline">
                        Exportar (.csv)
                      </button>
                    </>
                  )}
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
                  <div style={{ fontSize: '18px', fontWeight: 800, color: '#0f172a', fontFamily: 'monospace' }}>
                    Total: <span style={{ color: '#0f172a' }}>{formatCOP(montoTotal)}</span>
                  </div>
                  <button type="submit" disabled={saving} className="cad-btn-primary" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                    <span>{saving ? 'Guardando...' : 'Guardar Presupuesto'}</span>
                  </button>
                </div>
              </div>
            </form>
          </section>
          ) : (
            <div
              style={{
                backgroundColor: '#ffffff',
                border: '1px solid #cbd5e1',
                borderRadius: '10px',
                padding: '18px 24px',
                marginBottom: '24px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '16px',
                boxShadow: '0 1px 3px rgba(0,0,0,0.04)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                <div
                  style={{
                    width: '42px',
                    height: '42px',
                    borderRadius: '8px',
                    background: '#f1f5f9',
                    border: '1px solid #e2e8f0',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#2D5A33',
                  }}
                >
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7Z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                </div>
                <div>
                  <h3 style={{ margin: '0 0 4px', fontSize: '15px', color: '#0f172a', fontWeight: 700 }}>
                    Perfil Operador — Inspección y Consulta de Obras
                  </h3>
                  <p style={{ margin: 0, fontSize: '13px', color: '#64748b' }}>
                    Selecciona un proyecto para auditar sus partidas, revisar precios y descargar los consolidados en Excel o PDF.
                  </p>
                </div>
              </div>

              <div style={{ minWidth: '260px' }}>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 700, color: '#475569', marginBottom: '4px', textTransform: 'uppercase' }}>
                  Filtrar por Obra / Proyecto:
                </label>
                <select
                  value={selectedProyectoId}
                  onChange={(e) => setSelectedProyectoId(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    fontSize: '13px',
                    fontWeight: 600,
                    backgroundColor: '#ffffff',
                  }}
                >
                  {proyectos.map((p) => (
                    <option key={p.id_proyecto} value={p.id_proyecto}>
                      {p.nombre}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {/* BOX 2: PRESUPUESTOS REGISTRADOS PARA EL PROYECTO */}
          <section className="cad-panel" style={{ padding: '24px' }}>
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
                Presupuestos Registrados para el Proyecto Seleccionado
              </h3>
              {presupuestosProyecto.length > 0 && (
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button type="button" onClick={handleExportarListaPresupuestosExcel} className="cad-btn-primary" style={{ padding: '5px 12px', fontSize: '11.5px' }}>
                    Exportar Excel (.xls)
                  </button>
                  <button type="button" onClick={handleExportarListaPresupuestosCSV} className="cad-btn-outline" style={{ padding: '5px 12px', fontSize: '11.5px' }}>
                    CSV
                  </button>
                </div>
              )}
            </div>

            {presupuestosProyecto.length === 0 ? (
              <p style={{ color: '#64748b', fontSize: '13px' }}>
                No hay presupuestos registrados para este proyecto todavía.
              </p>
            ) : (
              <div className="cad-table-container">
                <table className="cad-light-table">
                  <thead>
                    <tr>
                      <th style={{ width: '8%' }}>ID</th>
                      <th style={{ width: '37%' }}>Categoría</th>
                      <th style={{ width: '18%', textAlign: 'right' }}>Monto Total</th>
                      <th style={{ width: '12%', textAlign: 'center' }}>Estado</th>
                      <th style={{ width: '10%' }}>Fecha</th>
                      <th style={{ width: '15%', textAlign: 'center' }}>Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {presupuestosProyecto.map((p) => {
                      const fecha = p.fecha_creacion
                        ? new Date(p.fecha_creacion).toLocaleDateString('es-ES')
                        : 'Reciente';
                      const esAprobado = p.estado?.toLowerCase() === 'aprobado';
                      const esRechazado = p.estado?.toLowerCase() === 'rechazado';

                      return (
                        <tr key={p.id_presupuesto}>
                          <td style={{ fontFamily: 'monospace', fontWeight: 700, color: '#2D5A33' }}>
                            #{p.id_presupuesto}
                          </td>
                          <td style={{ fontWeight: 600 }}>{p.categoria || 'Sin categoría'}</td>
                          <td style={{ textAlign: 'right', fontFamily: 'monospace', fontWeight: 700 }}>
                            {formatCOP(p.monto_total)}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <span
                              style={{
                                display: 'inline-block',
                                padding: '2px 8px',
                                borderRadius: '4px',
                                fontSize: '11px',
                                fontWeight: 700,
                                textTransform: 'capitalize',
                                background: esAprobado ? '#dcfce7' : esRechazado ? '#fee2e2' : '#fef9c3',
                                color: esAprobado ? '#15803d' : esRechazado ? '#b91c1c' : '#854d0e',
                              }}
                            >
                              {p.estado || 'pendiente'}
                            </span>
                          </td>
                          <td style={{ color: '#64748b', fontSize: '12.5px', fontFamily: 'monospace' }}>{fecha}</td>
                          <td style={{ textAlign: 'center' }}>
                            <div style={{ display: 'flex', gap: '6px', justifyContent: 'center', flexWrap: 'wrap' }}>
                              {esAdmin && !esAprobado && (
                                <button
                                  type="button"
                                  onClick={() => handleCambiarEstado(p.id_presupuesto, 'aprobado')}
                                  style={{
                                    background: '#dcfce7',
                                    color: '#15803d',
                                    border: '1px solid #bbf7d0',
                                    padding: '3px 8px',
                                    borderRadius: '4px',
                                    cursor: 'pointer',
                                    fontSize: '11px',
                                    fontWeight: 700,
                                  }}
                                  title="Aprobar presupuesto"
                                >
                                  Aprobar
                                </button>
                              )}
                              {esAdmin && !esRechazado && (
                                <button
                                  type="button"
                                  onClick={() => handleCambiarEstado(p.id_presupuesto, 'rechazado')}
                                  style={{
                                    background: '#fee2e2',
                                    color: '#b91c1c',
                                    border: '1px solid #fecaca',
                                    padding: '3px 8px',
                                    borderRadius: '4px',
                                    cursor: 'pointer',
                                    fontSize: '11px',
                                    fontWeight: 700,
                                  }}
                                  title="Rechazar presupuesto (requiere motivo)"
                                >
                                  Rechazar
                                </button>
                              )}
                              {puedeGestionar && (
                                <button
                                  type="button"
                                  onClick={() => handleCrearVersion(p.id_presupuesto)}
                                  className="cad-btn-outline"
                                  style={{ padding: '3px 8px', fontSize: '11px' }}
                                >
                                  + Versión
                                </button>
                              )}
                              <button
                                type="button"
                                onClick={() => handleVerVersiones(p.id_presupuesto)}
                                className="cad-btn-outline"
                                style={{ padding: '3px 8px', fontSize: '11px' }}
                              >
                                Historial
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}

      {/* MODAL HISTORIAL DE VERSIONES */}
      {modalVersiones && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.4)',
            backdropFilter: 'blur(2px)',
            display: 'grid',
            placeItems: 'center',
            zIndex: 100,
            padding: '16px',
          }}
          onClick={() => setModalVersiones(null)}
        >
          <div
            style={{
              background: '#ffffff',
              borderRadius: '12px',
              border: '1px solid #cbd5e1',
              boxShadow: '0 10px 25px rgba(0, 0, 0, 0.1)',
              width: 'min(640px, 100%)',
              padding: '24px',
            }}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '18px' }}>
              <div>
                <div style={{ fontSize: '11px', fontFamily: 'monospace', color: '#64748b', letterSpacing: '0.06em' }}>
                  VERSIONADO AUDITABLE
                </div>
                <h2 style={{ fontSize: '17px', fontWeight: 800, color: '#0f172a', margin: '4px 0 0 0' }}>
                  HISTORIAL DE VERSIONES (PRESUPUESTO #{modalVersiones})
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setModalVersiones(null)}
                style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', padding: '4px', display: 'flex' }}
                aria-label="Cerrar modal"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            {loadingVersiones ? (
              <p style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                Consultando trazabilidad histórica...
              </p>
            ) : versionesList.length === 0 ? (
              <p style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                Aún no se han generado versiones de respaldo para este presupuesto.
              </p>
            ) : (
              <div style={{ maxHeight: '380px', overflowY: 'auto', marginBottom: '20px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {versionesList.map((v) => (
                  <div
                    key={v.id_version}
                    style={{
                      border: '1px solid #e2e8f0',
                      borderRadius: '8px',
                      padding: '14px',
                      background: '#f8fafc',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                      <strong style={{ color: '#0f172a' }}>Versión #{v.numero_version}</strong>
                      <span style={{ fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                        {formatCOP(v.monto_total)}
                      </span>
                    </div>
                    <div style={{ fontSize: '12.5px', color: '#475569', marginBottom: '4px' }}>
                      Motivo: {v.motivo || 'Sin motivo registrado'}
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>
                      Fecha:{' '}
                      {v.fecha_creacion
                        ? new Date(v.fecha_creacion).toLocaleString('es-ES')
                        : 'Reciente'}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div style={{ textAlign: 'right' }}>
              <button type="button" className="cad-btn-outline" onClick={() => setModalVersiones(null)}>
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL ASISTENTE DE CÁLCULO PARAMÉTRICO POR M² */}
      {modalCalculoOpen && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.55)',
            backdropFilter: 'blur(3px)',
            display: 'grid',
            placeItems: 'center',
            zIndex: 120,
            padding: '16px',
          }}
          onClick={() => setModalCalculoOpen(false)}
        >
          <div
            style={{
              background: '#ffffff',
              borderRadius: '10px',
              border: '1px solid #C3E6D2',
              boxShadow: '0 20px 40px rgba(0, 0, 0, 0.15)',
              width: 'min(980px, 96vw)',
              maxHeight: '90vh',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
            }}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            {/* CABECERA DEL MODAL */}
            <div
              style={{
                padding: '18px 24px',
                borderBottom: '1px solid #E2E8F0',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                background: '#ffffff',
              }}
            >
              <div>
                <span
                  style={{
                    background: '#E8F5EE',
                    color: '#2D5A33',
                    padding: '2px 8px',
                    borderRadius: '4px',
                    fontSize: '10.5px',
                    fontWeight: 800,
                    letterSpacing: '0.04em',
                    border: '1px solid #C3E6D2',
                  }}
                >
                  MOTOR PARAMÉTRICO · CAD-OS v2.4
                </span>
                <h2 style={{ fontSize: '17px', fontWeight: 800, color: '#0f172a', margin: '6px 0 0' }}>
                  CALCULADORA DE MATERIALES POR m²
                </h2>
                <p style={{ margin: '3px 0 0', fontSize: '12px', color: '#64748b' }}>
                  Matriz técnica de rendimientos multi-obra en Pesos Colombianos (COP)
                </p>
              </div>

              <button
                type="button"
                onClick={() => setModalCalculoOpen(false)}
                style={{
                  background: 'none',
                  border: '1px solid #cbd5e1',
                  borderRadius: '6px',
                  color: '#64748b',
                  cursor: 'pointer',
                  padding: '5px 9px',
                  display: 'flex',
                  alignItems: 'center',
                  fontSize: '14px',
                }}
                aria-label="Cerrar modal"
              >
                ✕
              </button>
            </div>

            {/* CONTROLES PARAMÉTRICOS SUPERIORES */}
            <div
              style={{
                background: '#F4F7F5',
                borderBottom: '1px solid #E2E8F0',
                padding: '16px 24px',
                display: 'flex',
                flexDirection: 'column',
                gap: '14px',
              }}
            >
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
                  gap: '14px',
                  alignItems: 'flex-end',
                }}
              >
                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '11.5px',
                      fontWeight: 700,
                      color: '#475569',
                      marginBottom: '5px',
                      textTransform: 'uppercase',
                      letterSpacing: '0.03em',
                    }}
                  >
                    Tipo de Obra
                  </label>
                  <select
                    value={calcTipoObra}
                    onChange={(e) => handleCambiarTipoObra(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      fontWeight: 600,
                      backgroundColor: '#ffffff',
                      color: '#0f172a',
                    }}
                  >
                    <option value="vivienda">Vivienda Obra Nueva (Casa)</option>
                    <option value="bodega_industrial">Bodega Industrial / Pavimentación</option>
                    <option value="edificio">Edificio / Estructura Aporticada</option>
                    <option value="remodelacion">Remodelación / Adecuaciones</option>
                  </select>
                </div>

                <div>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      marginBottom: '5px',
                    }}
                  >
                    <label
                      style={{
                        fontSize: '11.5px',
                        fontWeight: 700,
                        color: '#475569',
                        textTransform: 'uppercase',
                        letterSpacing: '0.03em',
                      }}
                    >
                      Área de Trabajo (m²)
                    </label>
                    <div style={{ display: 'flex', gap: '4px' }}>
                      <button
                        type="button"
                        onClick={() => handleAumentarArea(10)}
                        style={{
                          background: '#ffffff',
                          border: '1px solid #cbd5e1',
                          borderRadius: '4px',
                          padding: '1px 6px',
                          fontSize: '10.5px',
                          fontWeight: 700,
                          color: '#475569',
                          cursor: 'pointer',
                        }}
                        title="Sumar 10 m²"
                      >
                        +10
                      </button>
                      <button
                        type="button"
                        onClick={() => handleAumentarArea(50)}
                        style={{
                          background: '#ffffff',
                          border: '1px solid #cbd5e1',
                          borderRadius: '4px',
                          padding: '1px 6px',
                          fontSize: '10.5px',
                          fontWeight: 700,
                          color: '#475569',
                          cursor: 'pointer',
                        }}
                        title="Sumar 50 m²"
                      >
                        +50
                      </button>
                      <button
                        type="button"
                        onClick={() => handleAumentarArea(100)}
                        style={{
                          background: '#ffffff',
                          border: '1px solid #cbd5e1',
                          borderRadius: '4px',
                          padding: '1px 6px',
                          fontSize: '10.5px',
                          fontWeight: 700,
                          color: '#475569',
                          cursor: 'pointer',
                        }}
                        title="Sumar 100 m²"
                      >
                        +100
                      </button>
                    </div>
                  </div>
                  <input
                    type="number"
                    min="1"
                    step="1"
                    value={calcArea}
                    onChange={(e) => setCalcArea(e.target.value)}
                    onBlur={() => ejecutarCalculoParametrico(calcTipoObra, calcArea, calcNivelAcabado, calcDesperdicio)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        ejecutarCalculoParametrico(calcTipoObra, calcArea, calcNivelAcabado, calcDesperdicio);
                      }
                    }}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      fontFamily: 'monospace',
                      fontWeight: 700,
                      backgroundColor: '#ffffff',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '11.5px',
                      fontWeight: 700,
                      color: '#475569',
                      marginBottom: '5px',
                      textTransform: 'uppercase',
                      letterSpacing: '0.03em',
                    }}
                  >
                    Desperdicio (%)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="50"
                    step="1"
                    value={calcDesperdicio}
                    onChange={(e) => setCalcDesperdicio(e.target.value)}
                    onBlur={() => ejecutarCalculoParametrico(calcTipoObra, calcArea, calcNivelAcabado, calcDesperdicio)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      fontFamily: 'monospace',
                      backgroundColor: '#ffffff',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>

                <div>
                  <button
                    type="button"
                    disabled={calcCalculando}
                    onClick={() => ejecutarCalculoParametrico(calcTipoObra, calcArea, calcNivelAcabado, calcDesperdicio)}
                    style={{
                      width: '100%',
                      background: '#2D5A33',
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '6px',
                      padding: '9px 14px',
                      fontSize: '12.5px',
                      fontWeight: 700,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      opacity: calcCalculando ? 0.7 : 1,
                    }}
                  >
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
                    </svg>
                    <span>{calcCalculando ? 'Calculando...' : 'Recalcular'}</span>
                  </button>
                </div>
              </div>

              {/* SEGMENTED CONTROL: NIVEL DE ACABADO */}
              <div>
                <label
                  style={{
                    display: 'block',
                    fontSize: '11px',
                    fontWeight: 700,
                    color: '#475569',
                    marginBottom: '6px',
                    textTransform: 'uppercase',
                    letterSpacing: '0.03em',
                  }}
                >
                  Nivel de Acabado
                </label>
                <div
                  style={{
                    display: 'inline-flex',
                    background: '#e2e8f0',
                    padding: '3px',
                    borderRadius: '7px',
                    gap: '2px',
                  }}
                >
                  {[
                    { id: 'obra_gris', label: 'Obra Gris' },
                    { id: 'estandar', label: 'Estándar' },
                    { id: 'completo', label: 'Acabado Completo' },
                  ].map((seg) => {
                    const isActive = calcNivelAcabado === seg.id;
                    return (
                      <button
                        key={seg.id}
                        type="button"
                        onClick={() => handleCambiarNivelAcabado(seg.id)}
                        style={{
                          background: isActive ? '#2D5A33' : 'transparent',
                          color: isActive ? '#ffffff' : '#334155',
                          border: 'none',
                          borderRadius: '5px',
                          padding: '6px 16px',
                          fontSize: '12px',
                          fontWeight: isActive ? 700 : 500,
                          cursor: 'pointer',
                          transition: 'all 120ms ease',
                          boxShadow: isActive ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                        }}
                      >
                        {seg.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* TABLA DE PREVISUALIZACIÓN CON AGRUPACIÓN POR ETAPA */}
            <div
              style={{
                flex: 1,
                overflowY: 'auto',
                padding: '20px 24px',
                background: '#ffffff',
              }}
            >
              {calcError && (
                <div
                  style={{
                    background: '#fee2e2',
                    color: '#b91c1c',
                    padding: '10px 14px',
                    borderRadius: '6px',
                    marginBottom: '14px',
                    fontSize: '12.5px',
                    border: '1px solid #fecaca',
                  }}
                >
                  {calcError}
                </div>
              )}

              {calcCalculando ? (
                <div style={{ textAlign: 'center', padding: '40px 0', color: '#64748b' }}>
                  <p style={{ margin: 0, fontWeight: 600 }}>Calculando rendimientos paramétricos...</p>
                </div>
              ) : !calcResultado || !calcResultado.etapas || calcResultado.etapas.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '40px 0', color: '#64748b' }}>
                  <p style={{ margin: 0 }}>No hay materiales para calcular con estos parámetros.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '22px' }}>
                  {calcResultado.etapas.map((etapa) => {
                    const etapaMats = etapa.materiales || [];
                    const allSelected = etapaMats.every((m, idx) => {
                      const k = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
                      return !!calcSeleccionados[k];
                    });
                    const etapaSubtotalSeleccionado = etapaMats.reduce((acc, m, idx) => {
                      const k = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
                      if (calcSeleccionados[k]) {
                        return acc + (Number(m.subtotal) || 0);
                      }
                      return acc;
                    }, 0);

                    return (
                      <div
                        key={etapa.nombre}
                        style={{
                          border: '1px solid #e2e8f0',
                          borderRadius: '8px',
                          overflow: 'hidden',
                        }}
                      >
                        {/* CABECERA DE ETAPA */}
                        <div
                          style={{
                            background: '#F8FAFC',
                            padding: '10px 16px',
                            borderBottom: '1px solid #e2e8f0',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                          }}
                        >
                          <label
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '10px',
                              cursor: 'pointer',
                              fontWeight: 800,
                              fontSize: '13px',
                              color: '#0f172a',
                              textTransform: 'uppercase',
                              letterSpacing: '0.04em',
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={allSelected}
                              onChange={() => handleToggleEtapa(etapaMats)}
                              style={{ width: '15px', height: '15px', accentColor: '#2D5A33', cursor: 'pointer' }}
                            />
                            <span>ETAPA: {etapa.nombre}</span>
                            <span
                              style={{
                                fontSize: '11px',
                                color: '#64748b',
                                fontWeight: 500,
                              }}
                            >
                              ({etapaMats.length} insumos)
                            </span>
                          </label>

                          <div
                            style={{
                              fontSize: '12.5px',
                              fontFamily: 'monospace',
                              fontWeight: 700,
                              color: '#2D5A33',
                              fontVariantNumeric: 'tabular-nums',
                            }}
                          >
                            Subtotal Etapa: {formatCOP(etapaSubtotalSeleccionado)}
                          </div>
                        </div>

                        {/* TABLA DE MATERIALES DE ESTA ETAPA */}
                        <table className="cad-light-table" style={{ margin: 0, width: '100%' }}>
                          <thead>
                            <tr style={{ background: '#ffffff', borderBottom: '1px solid #f1f5f9' }}>
                              <th style={{ width: '40px', textAlign: 'center' }}></th>
                              <th>Insumo / Especificación</th>
                              <th style={{ width: '90px', textAlign: 'center' }}>Unidad</th>
                              <th style={{ width: '130px', textAlign: 'right' }}>Cantidad</th>
                              <th style={{ width: '140px', textAlign: 'right' }}>P. Unitario</th>
                              <th style={{ width: '150px', textAlign: 'right' }}>Subtotal</th>
                            </tr>
                          </thead>
                          <tbody>
                            {etapaMats.map((m, idx) => {
                              const key = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
                              const isChecked = !!calcSeleccionados[key];
                              return (
                                <tr
                                  key={key}
                                  style={{
                                    backgroundColor: isChecked ? '#ffffff' : '#fafafa',
                                    opacity: isChecked ? 1 : 0.55,
                                    cursor: 'pointer',
                                  }}
                                  onClick={() => handleToggleItem(key)}
                                >
                                  <td style={{ textAlign: 'center' }} onClick={(e) => e.stopPropagation()}>
                                    <input
                                      type="checkbox"
                                      checked={isChecked}
                                      onChange={() => handleToggleItem(key)}
                                      style={{ width: '15px', height: '15px', accentColor: '#2D5A33', cursor: 'pointer' }}
                                    />
                                  </td>
                                  <td>
                                    <div style={{ fontWeight: 600, color: '#0f172a', fontSize: '12.5px' }}>
                                      {m.nombre}
                                    </div>
                                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '1px' }}>
                                      Rendimiento: {m.rendimiento_por_m2} / m²
                                    </div>
                                  </td>
                                  <td style={{ textAlign: 'center' }}>
                                    <span
                                      style={{
                                        background: '#f1f5f9',
                                        color: '#334155',
                                        padding: '2px 6px',
                                        borderRadius: '4px',
                                        fontSize: '10.5px',
                                        fontWeight: 700,
                                        fontFamily: 'monospace',
                                        border: '1px solid #e2e8f0',
                                      }}
                                    >
                                      {m.unidad_medida}
                                    </span>
                                  </td>
                                  <td
                                    style={{
                                      textAlign: 'right',
                                      fontFamily: 'monospace',
                                      fontWeight: 700,
                                      fontSize: '13px',
                                      color: '#0f172a',
                                      fontVariantNumeric: 'tabular-nums',
                                    }}
                                  >
                                    {Math.ceil(m.cantidad_sugerida)}
                                  </td>
                                  <td
                                    style={{
                                      textAlign: 'right',
                                      fontFamily: 'monospace',
                                      fontSize: '12.5px',
                                      color: '#475569',
                                      fontVariantNumeric: 'tabular-nums',
                                    }}
                                  >
                                    {formatCOP(m.precio_unitario)}
                                  </td>
                                  <td
                                    style={{
                                      textAlign: 'right',
                                      fontFamily: 'monospace',
                                      fontWeight: 700,
                                      fontSize: '13px',
                                      color: '#2D5A33',
                                      fontVariantNumeric: 'tabular-nums',
                                    }}
                                  >
                                    {formatCOP(m.subtotal)}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* PIE DEL MODAL CON GRAN TOTAL Y BOTÓN DE APLICAR */}
            <div
              style={{
                padding: '16px 24px',
                borderTop: '1px solid #E2E8F0',
                background: '#ffffff',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '14px',
              }}
            >
              <div style={{ fontSize: '13px', color: '#64748b' }}>
                <strong style={{ color: '#0f172a' }}>
                  {Object.values(calcSeleccionados).filter(Boolean).length}
                </strong>{' '}
                de {(calcResultado?.materiales || []).length} insumos seleccionados
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '10.5px', fontWeight: 800, color: '#64748b', letterSpacing: '0.04em' }}>
                    GRAN TOTAL ESTIMADO
                  </div>
                  <div
                    style={{
                      fontSize: '18px',
                      fontWeight: 800,
                      color: '#2D5A33',
                      fontFamily: 'monospace',
                      fontVariantNumeric: 'tabular-nums',
                    }}
                  >
                    {formatCOP(
                      (calcResultado?.materiales || []).reduce((acc, m, idx) => {
                        const key = m.id_material ? `mat-${m.id_material}` : `idx-${idx}`;
                        if (calcSeleccionados[key]) {
                          return acc + (Number(m.subtotal) || 0);
                        }
                        return acc;
                      }, 0)
                    )}
                  </div>
                </div>

                <button
                  type="button"
                  className="cad-btn-outline"
                  onClick={() => setModalCalculoOpen(false)}
                >
                  Cancelar
                </button>

                <button
                  type="button"
                  onClick={handleAplicarCalculoAlPresupuesto}
                  disabled={calcCalculando || !calcResultado}
                  style={{
                    background: '#2D5A33',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '9px 18px',
                    fontSize: '13px',
                    fontWeight: 700,
                    cursor: 'pointer',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                    boxShadow: '0 2px 4px rgba(45, 90, 51, 0.25)',
                  }}
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                    <line x1="12" y1="5" x2="12" y2="19" />
                    <line x1="5" y1="12" x2="19" y2="12" />
                  </svg>
                  <span>+ Aplicar al Presupuesto</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* DIÁLOGO CAD MODAL PARA REEMPLAZAR CONFIRM/PROMPT */}
      <CadDialog
        isOpen={cadDialog.isOpen}
        title={cadDialog.title}
        message={cadDialog.message}
        type={cadDialog.type}
        placeholder={cadDialog.placeholder}
        defaultValue={cadDialog.defaultValue}
        confirmText={cadDialog.confirmText}
        cancelText={cadDialog.cancelText}
        onConfirm={cadDialog.onConfirm}
        onCancel={cadDialog.onCancel}
      />
    </div>
  );
}

export default PresupuestosPage;
