import { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { preciosService, materialesService } from '../services/api';
import { formatCOP } from '../utils/formatters';

export function InsumoCombobox({
  value,
  materiales = [],
  selectedItem = {},
  onSelect,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [isSearchingLive, setIsSearchingLive] = useState(false);
  const [liveResults, setLiveResults] = useState([]);
  const [hasSearchedLive, setHasSearchedLive] = useState(false);
  const [dropdownPos, setDropdownPos] = useState({ top: 0, left: 0, width: 360, showAbove: false });
  const containerRef = useRef(null);
  const dropdownRef = useRef(null);

  // Determinar el nombre visible actual
  const currentMaterial = materiales.find((m) => Number(m.id_material) === Number(value));
  const displayName = selectedItem?.nombre || currentMaterial?.nombre || '';

  useEffect(() => {
    // Sincronizar texto de búsqueda si cambia el valor
    if (!isOpen) {
      setSearchTerm(displayName);
    }
  }, [displayName, isOpen]);

  // Cerrar al hacer clic fuera (tanto del contenedor como del menú en el portal)
  useEffect(() => {
    const handleClickOutside = (e) => {
      const inContainer = containerRef.current && containerRef.current.contains(e.target);
      const inDropdown = dropdownRef.current && dropdownRef.current.contains(e.target);
      if (!inContainer && !inDropdown) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Calcular posición del dropdown flotante para el Portal
  useEffect(() => {
    if (!isOpen) return;

    const updatePosition = () => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom;
      const dropdownHeight = 340;
      const showAbove = spaceBelow < dropdownHeight && rect.top > dropdownHeight;

      const top = showAbove ? rect.top - 6 : rect.bottom + 6;
      const width = Math.max(rect.width, 360);
      let left = rect.left;
      if (left + width > window.innerWidth - 16) {
        left = window.innerWidth - width - 16;
      }
      if (left < 16) left = 16;

      setDropdownPos({
        top,
        left,
        width,
        showAbove,
      });
    };

    updatePosition();
    window.addEventListener('resize', updatePosition);
    window.addEventListener('scroll', updatePosition, true);

    return () => {
      window.removeEventListener('resize', updatePosition);
      window.removeEventListener('scroll', updatePosition, true);
    };
  }, [isOpen]);

  const filteredLocales = materiales.filter((m) => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    return (
      m.nombre.toLowerCase().includes(term) ||
      (m.descripcion && m.descripcion.toLowerCase().includes(term))
    );
  });

  const handleLiveSearch = async (e) => {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }
    const query = searchTerm.trim();
    if (!query) return;

    try {
      setIsSearchingLive(true);
      setHasSearchedLive(true);
      const res = await preciosService.buscarVivo(query);
      setLiveResults(Array.isArray(res) ? res : []);
    } catch {
      setLiveResults([]);
    } finally {
      setIsSearchingLive(false);
    }
  };

  const handleSelectLocal = (m) => {
    setIsOpen(false);
    setLiveResults([]);
    setHasSearchedLive(false);
    if (onSelect) {
      onSelect({
        id_material: m.id_material,
        nombre: m.nombre,
        precio_unitario: Number(m.precio_material) || 0,
        unidad_medida: m.unidad_medida || 'UND',
        proveedor: 'Catálogo Base',
        url_referencia: null,
      });
    }
  };

  const handleSelectStoreItem = async (item) => {
    try {
      // Guardar o verificar el insumo en la base de datos para obtener id_material
      const saved = await materialesService.guardarDesdeTienda({
        nombre: item.nombre,
        precio: item.precio,
        unidad_medida: 'UND',
        proveedor: item.tienda,
        url_referencia: item.url,
      });

      setIsOpen(false);
      setLiveResults([]);
      setHasSearchedLive(false);

      if (onSelect) {
        onSelect({
          id_material: saved.id_material,
          nombre: item.nombre,
          precio_unitario: Number(item.precio) || 0,
          unidad_medida: saved.unidad_medida || 'UND',
          proveedor: item.tienda,
          url_referencia: item.url,
        });
      }
    } catch {
      // Si falla la persistencia, usar fallback con el valor actual o 1
      setIsOpen(false);
      if (onSelect) {
        onSelect({
          id_material: value || 1,
          nombre: item.nombre,
          precio_unitario: Number(item.precio) || 0,
          unidad_medida: 'UND',
          proveedor: item.tienda,
          url_referencia: item.url,
        });
      }
    }
  };

  return (
    <div ref={containerRef} style={{ position: 'relative', width: '100%' }}>
      {/* INPUT TRIGGER */}
      <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
        <input
          type="text"
          value={isOpen ? searchTerm : displayName}
          onChange={(e) => {
            setSearchTerm(e.target.value);
            if (!isOpen) setIsOpen(true);
            setHasSearchedLive(false);
          }}
          onFocus={() => {
            setIsOpen(true);
            setSearchTerm('');
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              handleLiveSearch();
            } else if (e.key === 'Escape') {
              setIsOpen(false);
            }
          }}
          placeholder="Escribe o busca en tiendas..."
          style={{
            width: '100%',
            padding: '8px 30px 8px 10px',
            borderRadius: '6px',
            border: isOpen ? '1px solid #2D5A33' : '1px solid #cbd5e1',
            outline: 'none',
            fontSize: '13px',
            backgroundColor: '#ffffff',
            boxShadow: isOpen ? '0 0 0 2px rgba(45, 90, 51, 0.15)' : 'none',
            fontFamily: 'inherit',
          }}
        />
        <button
          type="button"
          onClick={() => {
            if (!isOpen) {
              setSearchTerm('');
              setIsOpen(true);
            } else {
              setIsOpen(false);
            }
          }}
          style={{
            position: 'absolute',
            right: '6px',
            background: 'none',
            border: 'none',
            padding: '4px',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            color: '#64748b',
          }}
          tabIndex={-1}
        >
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            style={{
              transform: isOpen ? 'rotate(180deg)' : 'none',
              transition: 'transform 150ms ease',
            }}
          >
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>
      </div>

      {/* DROPDOWN FLOTANTE RENDERIZADO CON PORTAL (SIN CLIPPING POR TABLA) */}
      {isOpen &&
        createPortal(
          <div
            ref={dropdownRef}
            style={{
              position: 'fixed',
              top: dropdownPos.showAbove ? undefined : `${dropdownPos.top}px`,
              bottom: dropdownPos.showAbove ? `${window.innerHeight - dropdownPos.top}px` : undefined,
              left: `${dropdownPos.left}px`,
              width: `${dropdownPos.width}px`,
              zIndex: 999999,
              backgroundColor: '#ffffff',
              border: '1px solid #cbd5e1',
              borderRadius: '8px',
              boxShadow: '0 12px 32px -4px rgba(15, 23, 42, 0.22), 0 8px 12px -6px rgba(15, 23, 42, 0.12)',
              maxHeight: '340px',
              overflowY: 'auto',
            }}
          >
            {/* BOTÓN / ACCIÓN DE BÚSQUEDA EN TIENDAS */}
            {searchTerm.trim().length > 0 && (
              <div
                style={{
                  padding: '8px 12px',
                  borderBottom: '1px solid #f1f5f9',
                  backgroundColor: '#F7FBF9',
                  position: 'sticky',
                  top: 0,
                  zIndex: 2,
                }}
              >
                <button
                  type="button"
                  onClick={handleLiveSearch}
                  disabled={isSearchingLive}
                  style={{
                    width: '100%',
                    background: '#2D5A33',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '7px 10px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '6px',
                    transition: 'background 150ms ease',
                  }}
                >
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                    <circle cx="11" cy="11" r="8" />
                    <line x1="21" y1="21" x2="16.65" y2="16.65" />
                  </svg>
                  <span>
                    {isSearchingLive
                      ? 'Buscando en Easy y Homecenter...'
                      : `Buscar "${searchTerm.trim()}" en Easy y Homecenter`}
                  </span>
                </button>
              </div>
            )}

            {/* RESULTADOS EN VIVO DE TIENDAS */}
            {isSearchingLive && (
              <div style={{ padding: '16px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                Consultando catálogos en vivo...
              </div>
            )}

            {hasSearchedLive && !isSearchingLive && liveResults.length > 0 && (
              <div style={{ borderBottom: '1px solid #e2e8f0', backgroundColor: '#fafafa' }}>
                <div
                  style={{
                    padding: '6px 12px',
                    fontSize: '10px',
                    fontWeight: 800,
                    color: '#D66928',
                    letterSpacing: '0.06em',
                    textTransform: 'uppercase',
                    borderBottom: '1px solid #f1f5f9',
                    background: '#FFF8F4',
                    position: 'sticky',
                    top: searchTerm.trim().length > 0 ? '48px' : 0,
                    zIndex: 1,
                  }}
                >
                  Resultados en Vivo (Easy / Homecenter)
                </div>
                {liveResults.map((item, idx) => {
                  const isEasy = item.tienda === 'Easy';
                  return (
                    <div
                      key={`live-${idx}`}
                      onClick={() => handleSelectStoreItem(item)}
                      style={{
                        padding: '8px 12px',
                        cursor: 'pointer',
                        borderBottom: '1px solid #f1f5f9',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: '8px',
                        transition: 'background 120ms ease',
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = '#f1f5f9')}
                      onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                    >
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '2px' }}>
                          <span
                            style={{
                              background: isEasy ? '#ea580c' : '#1e293b',
                              color: '#ffffff',
                              padding: '1px 5px',
                              borderRadius: '3px',
                              fontSize: '9.5px',
                              fontWeight: 700,
                              letterSpacing: '0.03em',
                            }}
                          >
                            {item.tienda}
                          </span>
                          <span
                            style={{
                              fontSize: '12.5px',
                              fontWeight: 600,
                              color: '#0f172a',
                              whiteSpace: 'nowrap',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                            }}
                            title={item.nombre}
                          >
                            {item.nombre}
                          </span>
                        </div>
                        {item.url && (
                          <span style={{ fontSize: '10.5px', color: '#64748b' }}>
                            Tienda Oficial Colombia
                          </span>
                        )}
                      </div>
                      <div style={{ textAlign: 'right', flexShrink: 0 }}>
                        <span
                          style={{
                            fontSize: '12.5px',
                            fontWeight: 700,
                            color: '#2D5A33',
                            fontFamily: 'monospace',
                            fontVariantNumeric: 'tabular-nums',
                          }}
                        >
                          {formatCOP(item.precio)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {hasSearchedLive && !isSearchingLive && liveResults.length === 0 && (
              <div style={{ padding: '10px 12px', fontSize: '12px', color: '#94a3b8', textAlign: 'center' }}>
                No se encontraron coincidencias en las tiendas externas.
              </div>
            )}

            {/* SECCIÓN CATÁLOGO LOCAL */}
            <div>
              <div
                style={{
                  padding: '6px 12px',
                  fontSize: '10px',
                  fontWeight: 800,
                  color: '#64748b',
                  letterSpacing: '0.06em',
                  textTransform: 'uppercase',
                  borderBottom: '1px solid #f1f5f9',
                  background: '#f8fafc',
                  position: 'sticky',
                  top: 0,
                  zIndex: 1,
                }}
              >
                Catálogo Base Constructora H.R. ({filteredLocales.length})
              </div>

              {filteredLocales.length === 0 ? (
                <div style={{ padding: '14px 12px', textAlign: 'center', fontSize: '12px', color: '#64748b' }}>
                  Sin coincidencias locales. Usa el botón de arriba para buscar en Easy y Homecenter.
                </div>
              ) : (
                filteredLocales.map((m) => {
                  const isSelected = Number(m.id_material) === Number(value);
                  return (
                    <div
                      key={m.id_material}
                      onClick={() => handleSelectLocal(m)}
                      style={{
                        padding: '8px 12px',
                        cursor: 'pointer',
                        borderBottom: '1px solid #f8fafc',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        backgroundColor: isSelected ? '#E8F5EE' : 'transparent',
                        transition: 'background 120ms ease',
                      }}
                      onMouseEnter={(e) => {
                        if (!isSelected) e.currentTarget.style.backgroundColor = '#f8fafc';
                      }}
                      onMouseLeave={(e) => {
                        if (!isSelected) e.currentTarget.style.backgroundColor = 'transparent';
                      }}
                    >
                      <div>
                        <div
                          style={{
                            fontSize: '12.5px',
                            fontWeight: isSelected ? 700 : 500,
                            color: isSelected ? '#2D5A33' : '#0f172a',
                          }}
                        >
                          {m.nombre}
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>
                          Unidad: {m.unidad_medida || 'UND'}
                        </div>
                      </div>
                      <div
                        style={{
                          fontSize: '12.5px',
                          fontWeight: 600,
                          color: '#334155',
                          fontFamily: 'monospace',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {formatCOP(m.precio_material)}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}
