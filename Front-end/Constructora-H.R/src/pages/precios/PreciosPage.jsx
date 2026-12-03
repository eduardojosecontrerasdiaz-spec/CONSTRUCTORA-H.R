import { useState, useEffect } from 'react';
import { preciosService, materialesService } from '../../services/api';
import { formatCOP } from '../../utils/formatters';
import { useToast } from '../../context/ToastContext';

const getEasyLink = (prov, nombre) => {
  const url = prov?.enlace;
  if (url && url.length > 25 && url !== 'https://www.easy.com.co' && !url.endsWith('easy.com.co/')) {
    return url;
  }
  const query = encodeURIComponent(nombre.replace(/[/\\?%*:|"<>]/g, '').trim());
  return `https://www.easy.com.co/${query}`;
};

const getHomecenterLink = (prov, nombre) => {
  const url = prov?.enlace;
  if (url && url.length > 30 && !url.includes('/category/') && url !== 'https://www.homecenter.com.co') {
    return url;
  }
  const query = encodeURIComponent(nombre.replace(/[/\\?%*:|"<>]/g, '').trim());
  return `https://www.homecenter.com.co/homecenter-co/search/?Ntt=${query}`;
};

export function PreciosPage() {
  const { showToast } = useToast();
  const [materiales, setMateriales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [updatingStore, setUpdatingStore] = useState(null);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [activeTab, setActiveTab] = useState('comparativa'); // 'comparativa' | 'easy' | 'homecenter'

  // Modal para ver historial de precios de un material
  const [modalHistorial, setModalHistorial] = useState(null);
  const [historialData, setHistorialData] = useState([]);
  const [loadingHistorial, setLoadingHistorial] = useState(false);

  // Búsqueda en vivo contra tiendas Easy Colombia y Homecenter Colombia
  const [resultadosVivo, setResultadosVivo] = useState([]);
  const [buscandoVivo, setBuscandoVivo] = useState(false);
  const [guardandoId, setGuardandoId] = useState(null);
  const [mensajeVivo, setMensajeVivo] = useState(null);

  const cargarDatos = async () => {
    try {
      setLoading(true);
      setError(null);
      const matData = await materialesService.getAll().catch(() => []);
      setMateriales(matData);
    } catch (err) {
      setError(err.message || 'Error al cargar los precios');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargarDatos();
  }, []);

  const handleActualizarPrecios = async (proveedor = 'todos') => {
    setUpdating(true);
    setUpdatingStore(proveedor);
    setSuccessMessage(null);
    setError(null);
    try {
      const res = await preciosService.actualizarPrecios(proveedor);
      const provNombre =
        proveedor === 'todos'
          ? 'Easy Colombia y Homecenter'
          : proveedor === 'easy_colombia'
          ? 'Easy Colombia'
          : 'Homecenter Colombia';

      setSuccessMessage(
        `Precios sincronizados con éxito desde ${provNombre}. Insumos procesados: ${res.resumen?.procesados || 6}`
      );
      await cargarDatos();
    } catch (err) {
      setError(`Error durante la sincronización: ${err.message}`);
    } finally {
      setUpdating(false);
      setUpdatingStore(null);
    }
  };

  const handleVerHistorial = async (idMaterial, nombreMaterial) => {
    setModalHistorial(nombreMaterial);
    setLoadingHistorial(true);
    try {
      const data = await preciosService.getHistorialMaterial(idMaterial);
      setHistorialData(data);
    } catch (err) {
      showToast(`Error al cargar historial: ${err.message}`, 'error');
    } finally {
      setLoadingHistorial(false);
    }
  };

  const handleBuscarEnVivo = async (e) => {
    if (e) e.preventDefault();
    const query = searchTerm.trim();
    if (!query) return;

    try {
      setBuscandoVivo(true);
      setError(null);
      const res = await preciosService.buscarVivo(query);
      setResultadosVivo(Array.isArray(res) ? res : []);
      if (!res || res.length === 0) {
        setMensajeVivo(`No se encontraron resultados en tiendas para "${query}".`);
      } else {
        setMensajeVivo(`${res.length} productos comparados en vivo en Easy y Homecenter.`);
      }
    } catch (err) {
      setError(`Error en búsqueda en vivo: ${err.message}`);
    } finally {
      setBuscandoVivo(false);
    }
  };

  const handleAgregarAlCatalogo = async (prod, idx) => {
    try {
      setGuardandoId(`prod-${idx}`);
      await materialesService.guardarDesdeTienda({
        nombre: prod.nombre,
        precio: prod.precio,
        unidad_medida: 'UND',
        proveedor: prod.tienda,
        url_referencia: prod.url,
      });
      setSuccessMessage(`¡"${prod.nombre}" agregado exitosamente al catálogo base!`);
      showToast(`¡"${prod.nombre}" agregado exitosamente al catálogo base!`, 'success');
      await cargarDatos();
      setTimeout(() => setSuccessMessage(null), 4500);
    } catch (err) {
      showToast(`Error al agregar al catálogo: ${err.message}`, 'error');
    } finally {
      setGuardandoId(null);
    }
  };

  const filteredMateriales = materiales.filter((m) => {
    const term = searchTerm.toLowerCase();
    return (
      m.nombre.toLowerCase().includes(term) ||
      (m.descripcion && m.descripcion.toLowerCase().includes(term)) ||
      (m.unidad_medida && m.unidad_medida.toLowerCase().includes(term))
    );
  });

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADER SECTION */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            PRECIOS & MERCADO / COMPARADOR MULTITIENDA Y SCRAPING
          </div>
          <h1 className="cad-page-title">COMPARADOR MULTITIENDA Y SCRAPING</h1>
          <p className="cad-page-subtitle">
            Monitoreo en tiempo real de precios de construcción en Colombia (Easy vs. Homecenter).
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
          <button
            type="button"
            className="cad-btn-outline"
            onClick={() => handleActualizarPrecios('easy_colombia')}
            disabled={updating}
            title="Actualizar catálogo desde Easy Colombia"
          >
            <span style={{ color: '#ea580c', fontSize: '10px' }}>●</span>
            <span>{updating && updatingStore === 'easy_colombia' ? 'Actualizando Easy...' : 'Actualizar Easy'}</span>
          </button>

          <button
            type="button"
            className="cad-btn-outline"
            onClick={() => handleActualizarPrecios('homecenter_colombia')}
            disabled={updating}
            title="Actualizar catálogo desde Homecenter Colombia"
          >
            <span style={{ color: '#334155', fontSize: '10px' }}>●</span>
            <span>{updating && updatingStore === 'homecenter_colombia' ? 'Actualizando Homecenter...' : 'Actualizar Homecenter'}</span>
          </button>

          <button
            type="button"
            className="cad-btn-primary"
            onClick={() => handleActualizarPrecios('todos')}
            disabled={updating}
            title="Sincronizar multitienda simultáneo"
          >
            <span>+</span>
            <span>{updating && updatingStore === 'todos' ? 'Sincronizando...' : 'Sincronizar Ambos'}</span>
          </button>
        </div>
      </div>

      {/* MENSAJES DE ESTADO */}
      {successMessage && (
        <div
          style={{
            background: '#dcfce7',
            color: '#15803d',
            padding: '12px 16px',
            borderRadius: '8px',
            marginBottom: '16px',
            border: '1px solid #bbf7d0',
            fontSize: '13px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" />
          </svg>
          <span>{successMessage}</span>
        </div>
      )}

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

      {/* TARJETAS RESUMEN DE PROVEEDORES */}
      <div className="cad-provider-grid">
        <div className="cad-provider-card cad-provider-hr" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div className="cad-provider-badge" style={{ color: '#166534' }}>
              SISTEMA BASE
            </div>
            <h3 className="cad-provider-title">Constructora H.R.</h3>
            <p className="cad-provider-desc">
              6 insumos presupuestados en Pesos Colombianos (COP).
            </p>
          </div>
          <img
            src="/logo.png"
            alt="Constructora H.R."
            style={{ height: '48px', width: '48px', objectFit: 'contain', flexShrink: 0, marginLeft: '12px' }}
          />
        </div>

        <div className="cad-provider-card cad-provider-easy" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div className="cad-provider-badge" style={{ color: '#ea580c' }}>
              PROVEEDOR 1
            </div>
            <h3 className="cad-provider-title">Easy Colombia (Cencosud)</h3>
            <p className="cad-provider-desc">
              API Pública de Catálogo VTEX Colombia (Pesos COP).
            </p>
          </div>
          <img
            src="/easy-logo.svg"
            alt="Easy Colombia"
            style={{ height: '34px', width: 'auto', objectFit: 'contain', flexShrink: 0, marginLeft: '12px' }}
          />
        </div>

        <div className="cad-provider-card cad-provider-homecenter" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div className="cad-provider-badge" style={{ color: '#334155' }}>
              PROVEEDOR 2
            </div>
            <h3 className="cad-provider-title">Homecenter Colombia (Sodimac)</h3>
            <p className="cad-provider-desc">
              Conector Headless Playwright / Next.js State Deserializer.
            </p>
          </div>
          <img
            src="/homecenter-logo.svg"
            alt="Homecenter Colombia"
            style={{ height: '36px', width: 'auto', objectFit: 'contain', flexShrink: 0, marginLeft: '12px' }}
          />
        </div>
      </div>

      {/* SEARCH Y TABS TOOLBAR */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          flexWrap: 'wrap',
          gap: '16px',
          marginBottom: '20px',
        }}
      >
        <div style={{ flex: '1', minWidth: '320px' }}>
          <div className="cad-search-card" style={{ marginBottom: 0 }}>
            <span className="cad-search-icon" style={{ display: 'flex', alignItems: 'center' }}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
            </span>
            <input
              type="text"
              className="cad-search-input"
              placeholder="Buscar insumo por nombre o especificación técnica (presiona Enter para buscar en tiendas)..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleBuscarEnVivo(e);
              }}
            />
          </div>

          {/* BANNER / BOTÓN DE BÚSQUEDA EN VIVO */}
          {searchTerm.trim().length > 0 && (
            <div style={{ marginTop: '8px', display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <button
                type="button"
                onClick={handleBuscarEnVivo}
                disabled={buscandoVivo}
                style={{
                  background: '#2D5A33',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '6px 12px',
                  fontSize: '12px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                  transition: 'background 150ms ease',
                }}
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <circle cx="11" cy="11" r="8" />
                  <line x1="21" y1="21" x2="16.65" y2="16.65" />
                </svg>
                <span>
                  {buscandoVivo
                    ? 'Consultando en vivo...'
                    : `Buscar "${searchTerm.trim()}" en vivo en Easy y Homecenter`}
                </span>
              </button>

              {resultadosVivo.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setResultadosVivo([]);
                    setMensajeVivo(null);
                  }}
                  style={{
                    background: 'none',
                    border: '1px solid #cbd5e1',
                    color: '#64748b',
                    borderRadius: '6px',
                    padding: '5px 10px',
                    fontSize: '11px',
                    cursor: 'pointer',
                  }}
                >
                  Cerrar resultados en vivo
                </button>
              )}
            </div>
          )}
        </div>

        {/* TABS SELECTOR */}
        <div className="cad-tab-group">
          <button
            type="button"
            className={`cad-tab-btn ${activeTab === 'comparativa' ? 'active' : ''}`}
            onClick={() => setActiveTab('comparativa')}
          >
            <span>⊞</span>
            <span>Comparador Multitienda</span>
          </button>

          <button
            type="button"
            className={`cad-tab-btn ${activeTab === 'easy' ? 'active' : ''}`}
            onClick={() => setActiveTab('easy')}
          >
            <span>○</span>
            <span>Solo Easy</span>
          </button>

          <button
            type="button"
            className={`cad-tab-btn ${activeTab === 'homecenter' ? 'active' : ''}`}
            onClick={() => setActiveTab('homecenter')}
          >
            <span>○</span>
            <span>Solo Homecenter</span>
          </button>
        </div>
      </div>

      {/* SECCIÓN DE RESULTADOS EN VIVO DE TIENDAS (EASY Y HOMECENTER) */}
      {resultadosVivo.length > 0 && (
        <section
          className="cad-panel"
          style={{
            padding: '20px 24px',
            marginBottom: '24px',
            border: '1px solid #C3E6D2',
            background: '#ffffff',
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: '16px',
              flexWrap: 'wrap',
              gap: '10px',
            }}
          >
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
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
                  SCRAPING EN VIVO
                </span>
                <h3 style={{ margin: 0, fontSize: '15px', fontWeight: 800, color: '#0f172a' }}>
                  RESULTADOS EN TIENDAS: EASY & HOMECENTER COLOMBIA
                </h3>
              </div>
              <p style={{ margin: '3px 0 0', fontSize: '12.5px', color: '#64748b' }}>
                {mensajeVivo || `${resultadosVivo.length} insumos consultados en tiempo real`}
              </p>
            </div>

            <button
              type="button"
              onClick={() => {
                setResultadosVivo([]);
                setMensajeVivo(null);
              }}
              style={{
                background: '#f1f5f9',
                border: '1px solid #cbd5e1',
                color: '#475569',
                padding: '6px 12px',
                borderRadius: '6px',
                fontSize: '11.5px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Ocultar resultados
            </button>
          </div>

          <div className="cad-table-container">
            <table className="cad-light-table">
              <thead>
                <tr>
                  <th style={{ width: '130px' }}>Tienda</th>
                  <th>Insumo / Producto Encontrado</th>
                  <th style={{ textAlign: 'right', width: '150px' }}>Precio (COP)</th>
                  <th style={{ textAlign: 'center', width: '140px' }}>Enlace Directo</th>
                  <th style={{ textAlign: 'right', width: '180px' }}>Acción</th>
                </tr>
              </thead>
              <tbody>
                {resultadosVivo.map((item, idx) => {
                  const isEasy = item.tienda === 'Easy';
                  const isSaving = guardandoId === `prod-${idx}`;
                  return (
                    <tr key={`live-table-${idx}`}>
                      <td>
                        <span
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '6px',
                            background: isEasy ? '#fff7ed' : '#f1f5f9',
                            color: isEasy ? '#c2410c' : '#0f172a',
                            border: `1px solid ${isEasy ? '#fed7aa' : '#e2e8f0'}`,
                            padding: '3px 8px',
                            borderRadius: '5px',
                            fontSize: '11px',
                            fontWeight: 700,
                          }}
                        >
                          <span
                            style={{
                              width: '7px',
                              height: '7px',
                              borderRadius: '50%',
                              backgroundColor: isEasy ? '#ea580c' : '#334155',
                            }}
                          />
                          <span>{item.tienda}</span>
                        </span>
                      </td>
                      <td>
                        <div style={{ fontWeight: 600, color: '#0f172a', fontSize: '13px' }}>
                          {item.nombre}
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                          {item.marca && <span>Marca: {item.marca} • </span>}
                          <span>Disponible en tienda oficial de Colombia</span>
                        </div>
                      </td>
                      <td
                        style={{
                          textAlign: 'right',
                          fontFamily: 'monospace',
                          fontWeight: 700,
                          fontSize: '13.5px',
                          color: '#2D5A33',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {formatCOP(item.precio)}
                      </td>
                      <td style={{ textAlign: 'center' }}>
                        {item.url ? (
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '4px',
                              fontSize: '11.5px',
                              color: '#2D5A33',
                              fontWeight: 600,
                              textDecoration: 'none',
                              padding: '4px 8px',
                              borderRadius: '4px',
                              backgroundColor: '#E8F5EE',
                              border: '1px solid #C3E6D2',
                            }}
                          >
                            <span>Ver en tienda</span>
                            <span>↗</span>
                          </a>
                        ) : (
                          <span style={{ color: '#94a3b8', fontSize: '11px' }}>—</span>
                        )}
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        <button
                          type="button"
                          onClick={() => handleAgregarAlCatalogo(item, idx)}
                          disabled={isSaving}
                          style={{
                            background: '#D66928',
                            color: '#ffffff',
                            border: 'none',
                            borderRadius: '5px',
                            padding: '6px 12px',
                            fontSize: '11.5px',
                            fontWeight: 700,
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '5px',
                            transition: 'opacity 150ms ease',
                            opacity: isSaving ? 0.7 : 1,
                          }}
                        >
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                            <line x1="12" y1="5" x2="12" y2="19" />
                            <line x1="5" y1="12" x2="19" y2="12" />
                          </svg>
                          <span>{isSaving ? 'Guardando...' : '+ Agregar al catálogo'}</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* TABLA PRINCIPAL MULTITIENDA */}
      <section className="cad-panel" style={{ padding: '24px' }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'baseline',
            marginBottom: '18px',
            flexWrap: 'wrap',
            gap: '8px',
          }}
        >
          <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#0f172a', margin: 0 }}>
            {activeTab === 'comparativa'
              ? 'Matriz de Comparación: Presupuesto vs. Easy vs. Homecenter'
              : activeTab === 'easy'
              ? 'Catálogo de Precios: Easy Colombia'
              : 'Catálogo de Precios: Homecenter Colombia'}
          </h3>
          <span style={{ fontSize: '12px', color: '#64748b', fontFamily: 'monospace' }}>
            Valores expresados en Pesos Colombianos (COP)
          </span>
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: '60px', color: '#64748b' }}>
            Cargando catálogo multitienda...
          </div>
        ) : filteredMateriales.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '50px 20px', color: '#64748b' }}>
            <p style={{ fontSize: '14px', fontWeight: 600, color: '#334155', marginBottom: '6px' }}>
              No se encontraron insumos locales con "{searchTerm}".
            </p>
            <p style={{ fontSize: '12.5px', color: '#64748b', marginBottom: '16px' }}>
              Puedes buscar directamente en los catálogos en línea de Easy y Homecenter Colombia.
            </p>
            <button
              type="button"
              onClick={handleBuscarEnVivo}
              disabled={buscandoVivo}
              style={{
                background: '#2D5A33',
                color: '#ffffff',
                border: 'none',
                borderRadius: '6px',
                padding: '9px 18px',
                fontSize: '12.5px',
                fontWeight: 700,
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
              <span>{buscandoVivo ? 'Consultando tiendas en vivo...' : `Buscar "${searchTerm}" en Easy y Homecenter`}</span>
            </button>
          </div>
        ) : (
          <div className="cad-table-container">
            <table className="cad-light-table">
              <thead>
                <tr>
                  <th style={{ width: '30%' }}>Insumo</th>
                  <th style={{ textAlign: 'center', width: '10%' }}>Unidad</th>
                  <th style={{ textAlign: 'right', width: '15%' }}>Presupuesto Base</th>

                  {(activeTab === 'comparativa' || activeTab === 'easy') && (
                    <th style={{ textAlign: 'right', width: '15%' }}>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', justifyContent: 'flex-end' }}>
                        <img src="/easy-logo.svg" alt="Easy" style={{ height: '14px', width: 'auto' }} />
                        <span>Easy Colombia</span>
                      </span>
                    </th>
                  )}

                  {(activeTab === 'comparativa' || activeTab === 'homecenter') && (
                    <th style={{ textAlign: 'right', width: '15%' }}>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', justifyContent: 'flex-end' }}>
                        <img src="/homecenter-logo.svg" alt="Homecenter" style={{ height: '15px', width: 'auto' }} />
                        <span>Homecenter Colombia</span>
                      </span>
                    </th>
                  )}

                  {activeTab === 'comparativa' && (
                    <th style={{ textAlign: 'center', width: '20%' }}>Recomendación / Ahorro</th>
                  )}

                  <th style={{ textAlign: 'center', width: '10%' }}>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {filteredMateriales.map((m) => {
                  const pBase = Number(m.precio_material) || 0;
                  const pEasy = m.proveedores?.easy_colombia?.precio ?? null;
                  const pHomecenter = m.proveedores?.homecenter_colombia?.precio ?? null;

                  // Calcular mejor opción
                  let mejorOpcion = 'base';
                  let minPrecio = pBase;
                  let ahorro = 0;

                  if (pEasy && pEasy < minPrecio) {
                    minPrecio = pEasy;
                    mejorOpcion = 'easy';
                    ahorro = pBase - pEasy;
                  }
                  if (pHomecenter && pHomecenter < minPrecio) {
                    minPrecio = pHomecenter;
                    mejorOpcion = 'homecenter';
                    ahorro = pBase - pHomecenter;
                  }

                  return (
                    <tr key={m.id_material}>
                      {/* INSUMO */}
                      <td>
                        <div style={{ fontWeight: 700, color: '#0f172a' }}>{m.nombre}</div>
                        {m.descripcion && (
                          <div style={{ fontSize: '11.5px', color: '#64748b', marginTop: '2px' }}>
                            {m.descripcion}
                          </div>
                        )}
                      </td>

                      {/* UNIDAD */}
                      <td style={{ textAlign: 'center' }}>
                        <span
                          style={{
                            background: '#f1f5f9',
                            color: '#475569',
                            padding: '3px 8px',
                            borderRadius: '4px',
                            fontSize: '11.5px',
                            fontWeight: 700,
                            fontFamily: 'monospace',
                          }}
                        >
                          {m.unidad_medida}
                        </span>
                      </td>

                      {/* PRECIO BASE */}
                      <td style={{ textAlign: 'right', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                        {formatCOP(pBase)}
                      </td>

                      {/* EASY COLOMBIA */}
                      {(activeTab === 'comparativa' || activeTab === 'easy') && (
                        <td style={{ textAlign: 'right' }}>
                          {pEasy ? (
                            <div>
                              <div style={{ color: '#ea580c', fontWeight: 700, fontFamily: 'monospace' }}>
                                {formatCOP(pEasy)}
                              </div>
                              <a
                                href={getEasyLink(m.proveedores?.easy_colombia, m.nombre)}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  fontSize: '11px',
                                  color: '#ea580c',
                                  textDecoration: 'underline',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '2px',
                                  marginTop: '2px',
                                }}
                                title="Ver producto o catálogo en Easy Colombia"
                              >
                                Ver en Easy ↗
                              </a>
                            </div>
                          ) : (
                            <span style={{ color: '#94a3b8', fontSize: '12px' }}>No disponible</span>
                          )}
                        </td>
                      )}

                      {/* HOMECENTER COLOMBIA */}
                      {(activeTab === 'comparativa' || activeTab === 'homecenter') && (
                        <td style={{ textAlign: 'right' }}>
                          {pHomecenter ? (
                            <div>
                              <div style={{ color: '#334155', fontWeight: 700, fontFamily: 'monospace' }}>
                                {formatCOP(pHomecenter)}
                              </div>
                              <a
                                href={getHomecenterLink(m.proveedores?.homecenter_colombia, m.nombre)}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  fontSize: '11px',
                                  color: '#2D5A33',
                                  textDecoration: 'underline',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '2px',
                                  marginTop: '2px',
                                }}
                                title="Ver producto o catálogo en Homecenter Colombia"
                              >
                                Ver en Homecenter ↗
                              </a>
                            </div>
                          ) : (
                            <span style={{ color: '#94a3b8', fontSize: '12px' }}>No disponible</span>
                          )}
                        </td>
                      )}

                      {/* RECOMENDACIÓN / AHORRO */}
                      {activeTab === 'comparativa' && (
                        <td style={{ textAlign: 'center' }}>
                          {mejorOpcion === 'homecenter' ? (
                            <span className="cad-savings-badge">
                              <img src="/homecenter-logo.svg" alt="Homecenter" style={{ height: '12px', width: 'auto' }} />
                              <span>Homecenter · Ahorro {formatCOP(ahorro)}</span>
                            </span>
                          ) : mejorOpcion === 'easy' ? (
                            <span className="cad-savings-badge" style={{ background: '#ffedd5', color: '#c2410c', borderColor: '#fed7aa' }}>
                              <img src="/easy-logo.svg" alt="Easy" style={{ height: '11px', width: 'auto' }} />
                              <span>Easy · Ahorro {formatCOP(ahorro)}</span>
                            </span>
                          ) : (
                            <span style={{ color: '#64748b', fontSize: '11.5px', fontStyle: 'italic' }}>
                              Precio Base Óptimo
                            </span>
                          )}
                        </td>
                      )}

                      {/* ACCIONES */}
                      <td style={{ textAlign: 'center' }}>
                        <button
                          type="button"
                          className="cad-btn-outline"
                          onClick={() => handleVerHistorial(m.id_material, m.nombre)}
                          style={{ padding: '4px 10px', fontSize: '11.5px' }}
                        >
                          Historial
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* MODAL HISTORIAL DE PRECIOS */}
      {modalHistorial && (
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
          onClick={() => setModalHistorial(null)}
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
                  AUDITORÍA Y TRAZABILIDAD DE PRECIOS
                </div>
                <h2 style={{ fontSize: '17px', fontWeight: 800, color: '#0f172a', margin: '4px 0 0 0' }}>
                  {modalHistorial}
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setModalHistorial(null)}
                style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', padding: '4px', display: 'flex' }}
                aria-label="Cerrar modal"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            {loadingHistorial ? (
              <p style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                Consultando trazabilidad de scraping...
              </p>
            ) : historialData.length === 0 ? (
              <p style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                No hay historial de precios registrado para este insumo.
              </p>
            ) : (
              <div style={{ maxHeight: '350px', overflowY: 'auto', marginBottom: '20px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                <table className="cad-light-table" style={{ fontSize: '12.5px' }}>
                  <thead>
                    <tr>
                      <th>Fecha</th>
                      <th>Proveedor</th>
                      <th style={{ textAlign: 'right' }}>Precio</th>
                      <th style={{ textAlign: 'right' }}>Precio Lista</th>
                      <th>Vendedor</th>
                      <th style={{ textAlign: 'center' }}>Enlace</th>
                    </tr>
                  </thead>
                  <tbody>
                    {historialData.map((h) => {
                      const isEasy = h.proveedor === 'easy_colombia';
                      return (
                        <tr key={h.id_historial}>
                          <td style={{ color: '#64748b', fontFamily: 'monospace' }}>
                            {new Date(h.fecha_consulta).toLocaleString('es-ES')}
                          </td>
                          <td>
                            <span
                              style={{
                                background: isEasy ? '#ffedd5' : '#f1f5f9',
                                color: isEasy ? '#ea580c' : '#334155',
                                padding: '2px 8px',
                                borderRadius: '4px',
                                fontSize: '11px',
                                fontWeight: 700,
                              }}
                            >
                              {isEasy ? 'Easy' : 'Homecenter'}
                            </span>
                          </td>
                          <td style={{ textAlign: 'right', fontWeight: 700, color: '#0f172a', fontFamily: 'monospace' }}>
                            {formatCOP(h.precio)}
                          </td>
                          <td style={{ textAlign: 'right', color: '#94a3b8', fontFamily: 'monospace' }}>
                            {h.precio_lista ? formatCOP(h.precio_lista) : '-'}
                          </td>
                          <td style={{ color: '#64748b' }}>
                            {h.vendedor || (isEasy ? 'Easy Oficial' : 'Homecenter')}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            {h.enlace ? (
                              <a
                                href={h.enlace}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  fontSize: '11px',
                                  color: isEasy ? '#D66928' : '#2D5A33',
                                  textDecoration: 'underline',
                                  fontWeight: 600,
                                }}
                              >
                                Ver tienda ↗
                              </a>
                            ) : (
                              <span style={{ color: '#94a3b8' }}>-</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            <div style={{ textAlign: 'right' }}>
              <button
                type="button"
                className="cad-btn-outline"
                onClick={() => setModalHistorial(null)}
              >
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default PreciosPage;
