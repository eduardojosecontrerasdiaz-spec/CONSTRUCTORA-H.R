import { useState, useEffect, useRef } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { notificacionesService } from '../services/api';

export function Layout() {
  const { user, logout, esAdmin, esIngeniero, esOperador, puedeGestionar } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [currentTime, setCurrentTime] = useState('');
  const [notifOpen, setNotifOpen] = useState(false);
  const [notificaciones, setNotificaciones] = useState([]);
  const [conteoNoLeidas, setConteoNoLeidas] = useState(0);
  const [loadingNotifs, setLoadingNotifs] = useState(false);
  const notifRef = useRef(null);

  // Reloj digital en vivo en formato COT (Colombia Time)
  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      const fecha = now.toLocaleDateString('es-CO', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
      });
      const hora = now.toLocaleTimeString('es-CO', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false,
      });
      setCurrentTime(`${fecha} • ${hora} COT`);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const cargarConteoNoLeidas = async () => {
    try {
      const res = await notificacionesService.getConteoNoLeidas();
      setConteoNoLeidas(res.no_leidas || 0);
    } catch {
      // Silencioso en caso de error transitorio de red
    }
  };

  const cargarNotificaciones = async () => {
    setLoadingNotifs(true);
    try {
      const res = await notificacionesService.getAll();
      setNotificaciones(Array.isArray(res) ? res : []);
    } catch {
      setNotificaciones([]);
    } finally {
      setLoadingNotifs(false);
    }
  };

  // Carga inicial y refresco periódico cada 30 segundos
  useEffect(() => {
    cargarConteoNoLeidas();
    const interval = setInterval(cargarConteoNoLeidas, 30000);
    return () => clearInterval(interval);
  }, []);

  // Al abrir el panel, refrescar la lista completa
  useEffect(() => {
    if (notifOpen) {
      cargarNotificaciones();
      cargarConteoNoLeidas();
    }
  }, [notifOpen]);

  // Cerrar panel al hacer clic fuera del componente
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    };
    if (notifOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [notifOpen]);

  const handleMarcarLeida = async (idNotificacion) => {
    try {
      await notificacionesService.marcarLeida(idNotificacion);
      setNotificaciones((prev) =>
        prev.map((n) => (n.id_notificacion === idNotificacion ? { ...n, leida: true } : n))
      );
      setConteoNoLeidas((prev) => Math.max(0, prev - 1));
    } catch (e) {
      console.warn('Error al marcar notificación:', e);
    }
  };

  const handleMarcarTodasLeidas = async () => {
    try {
      await notificacionesService.marcarTodasLeidas();
      setNotificaciones((prev) => prev.map((n) => ({ ...n, leida: true })));
      setConteoNoLeidas(0);
    } catch (e) {
      console.warn('Error al marcar todas leídas:', e);
    }
  };

  const handleLogout = (e) => {
    e.preventDefault();
    logout();
    navigate('/login');
  };

  const closeMenu = () => setMobileMenuOpen(false);

  const userName = user
    ? `${user.nombre} ${user.apellido || ''}`.trim()
    : 'Mateo Vargas';
  const userPrefix = esAdmin
    ? 'ADMIN.'
    : esIngeniero
    ? 'ING.'
    : 'OPERADOR';

  return (
    <div className="cad-shell">
      {/* HEADER SUPERIOR TIPO TERMINAL CAD (LIGHT THEME) */}
      <header className="cad-header">
        <div className="cad-header-left">
          {/* BOTÓN MÓVIL */}
          <button
            type="button"
            className="cad-hamburger-btn"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Alternar navegación"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>

          {/* LOGO CORPORATIVO */}
          <div className="cad-brand">
            <img
              src="/logo.png"
              alt="Construindustria H.R."
              className="cad-logo-img"
            />
            <div className="cad-brand-info">
              <span className="cad-brand-title">CONSTRUINDUSTRIA H.R.</span>
              <span className="cad-brand-sub">TERMINAL DE INGENIERÍA Y ESTIMACIÓN • CAD-OS v2.4</span>
            </div>
          </div>
        </div>

        <div className="cad-header-right" style={{ display: 'flex', flexDirection: 'row', alignItems: 'center', gap: '14px' }}>
          {/* BOTÓN Y PANEL DE NOTIFICACIONES */}
          <div ref={notifRef} style={{ position: 'relative' }}>
            <button
              type="button"
              onClick={() => setNotifOpen(!notifOpen)}
              title="Notificaciones del sistema"
              style={{
                position: 'relative',
                background: notifOpen ? '#f1f5f9' : '#ffffff',
                border: '1px solid #cbd5e1',
                borderRadius: '6px',
                padding: '7px 9px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#334155',
                transition: 'all 0.15s ease',
              }}
              aria-label="Abrir panel de notificaciones"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                <path d="M13.73 21a2 2 0 0 1-3.46 0" />
              </svg>
              {conteoNoLeidas > 0 && (
                <span
                  style={{
                    position: 'absolute',
                    top: '-6px',
                    right: '-6px',
                    background: '#dc2626',
                    color: '#ffffff',
                    fontSize: '10px',
                    fontWeight: 800,
                    minWidth: '18px',
                    height: '18px',
                    borderRadius: '9px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: '0 4px',
                    boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
                  }}
                >
                  {conteoNoLeidas > 9 ? '9+' : conteoNoLeidas}
                </span>
              )}
            </button>

            {/* POPOVER PANEL DE NOTIFICACIONES */}
            {notifOpen && (
              <div
                style={{
                  position: 'absolute',
                  top: '100%',
                  right: 0,
                  marginTop: '8px',
                  width: '380px',
                  maxWidth: '92vw',
                  background: '#ffffff',
                  border: '1px solid #cbd5e1',
                  borderRadius: '8px',
                  boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.12), 0 8px 10px -6px rgba(0, 0, 0, 0.08)',
                  zIndex: 9999,
                  overflow: 'hidden',
                }}
              >
                {/* CABECERA DEL PANEL */}
                <div
                  style={{
                    padding: '10px 14px',
                    background: '#f8fafc',
                    borderBottom: '1px solid #e2e8f0',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 800, color: '#1e293b', letterSpacing: '0.05em' }}>
                      NOTIFICACIONES DEL SISTEMA
                    </span>
                    {conteoNoLeidas > 0 && (
                      <span
                        style={{
                          background: '#e0f2fe',
                          color: '#0369a1',
                          fontSize: '10px',
                          fontWeight: 700,
                          padding: '1px 6px',
                          borderRadius: '4px',
                        }}
                      >
                        {conteoNoLeidas} pendientes
                      </span>
                    )}
                  </div>
                  {conteoNoLeidas > 0 && (
                    <button
                      type="button"
                      onClick={handleMarcarTodasLeidas}
                      style={{
                        background: 'none',
                        border: 'none',
                        color: '#0284c7',
                        fontSize: '11px',
                        cursor: 'pointer',
                        padding: '2px 4px',
                        fontWeight: 600,
                      }}
                    >
                      Marcar todas leídas
                    </button>
                  )}
                </div>

                {/* LISTA DE NOTIFICACIONES */}
                <div style={{ maxHeight: '380px', overflowY: 'auto' }}>
                  {loadingNotifs ? (
                    <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                      Consultando registro de notificaciones...
                    </div>
                  ) : notificaciones.length === 0 ? (
                    <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                      No tiene notificaciones registradas.
                    </div>
                  ) : (
                    notificaciones.map((n) => {
                      const esRecuperacion = n.tipo === 'recuperacion';
                      return (
                        <div
                          key={n.id_notificacion}
                          style={{
                            padding: '12px 14px',
                            borderBottom: '1px solid #f1f5f9',
                            background: n.leida ? '#ffffff' : esRecuperacion ? '#fefce8' : '#f8fafc',
                            borderLeft: n.leida
                              ? '3px solid #cbd5e1'
                              : esRecuperacion
                              ? '3px solid #eab308'
                              : '3px solid #0284c7',
                            transition: 'background 0.15s ease',
                          }}
                        >
                          <div
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              marginBottom: '5px',
                            }}
                          >
                            <span
                              style={{
                                fontSize: '9.5px',
                                fontWeight: 800,
                                letterSpacing: '0.04em',
                                padding: '2px 6px',
                                borderRadius: '3px',
                                background: esRecuperacion ? '#fef3c7' : '#e0f2fe',
                                color: esRecuperacion ? '#854d0e' : '#0369a1',
                              }}
                            >
                              {esRecuperacion ? 'RECUPERACIÓN DE CLAVE' : n.tipo.toUpperCase()}
                            </span>
                            <span style={{ fontSize: '10.5px', color: '#94a3b8' }}>
                              {n.fecha_creacion
                                ? new Date(n.fecha_creacion).toLocaleString('es-CO', {
                                    month: '2-digit',
                                    day: '2-digit',
                                    hour: '2-digit',
                                    minute: '2-digit',
                                    hour12: false,
                                  })
                                : ''}
                            </span>
                          </div>

                          <p
                            style={{
                              fontSize: '12px',
                              color: '#334155',
                              margin: '4px 0 8px 0',
                              lineHeight: '1.45',
                              wordBreak: 'break-word',
                              fontWeight: esRecuperacion && !n.leida ? 600 : 400,
                            }}
                          >
                            {n.mensaje}
                          </p>

                          {!n.leida && (
                            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                              <button
                                type="button"
                                onClick={() => handleMarcarLeida(n.id_notificacion)}
                                style={{
                                  background: 'none',
                                  border: 'none',
                                  color: '#0284c7',
                                  fontSize: '11px',
                                  cursor: 'pointer',
                                  padding: '2px 0',
                                  fontWeight: 600,
                                }}
                              >
                                Marcar como leída
                              </button>
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </div>

          {/* BADGE DE USUARIO EN LÍNEA & RELOJ */}
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '3px' }}>
            <div className="cad-user-badge">
              <div className="cad-user-meta">
                <span className="cad-user-name">
                  {userPrefix} {userName.toUpperCase()}
                </span>
                <span className="cad-user-status">
                  <span className="cad-status-dot" /> EN LÍNEA
                  {esOperador && (
                    <span
                      style={{
                        background: '#fef3c7',
                        color: '#92400e',
                        border: '1px solid #fde68a',
                        padding: '1px 6px',
                        borderRadius: '4px',
                        fontSize: '9.5px',
                        fontWeight: 700,
                        marginLeft: '6px',
                        letterSpacing: '0.5px',
                      }}
                    >
                      MODO CONSULTA
                    </span>
                  )}
                </span>
              </div>
            </div>

            {/* RELOJ DIGITAL EN VIVO */}
            <div className="cad-clock">
              <span>{currentTime}</span>
            </div>
          </div>
        </div>
      </header>

      {/* CONTENEDOR PRINCIPAL: SIDEBAR + MAIN CANVAS */}
      <div className="cad-body">
        {/* OVERLAY BACKDROP EN MÓVIL */}
        {mobileMenuOpen && (
          <div
            className="cad-backdrop"
            onClick={closeMenu}
            aria-hidden="true"
          />
        )}

        {/* SIDEBAR TÉCNICO COMPACTO */}
        <aside className={`cad-sidebar ${mobileMenuOpen ? 'open' : ''}`}>
          <nav className="cad-nav">
            <NavLink
              to="/dashboard"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Dashboard de Control"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <rect x="3" y="3" width="7" height="7" rx="1" />
                  <rect x="14" y="3" width="7" height="7" rx="1" />
                  <rect x="14" y="14" width="7" height="7" rx="1" />
                  <rect x="3" y="14" width="7" height="7" rx="1" />
                </svg>
              </span>
              <span className="cad-nav-label">Dashboard</span>
            </NavLink>

            <NavLink
              to="/clientes"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Cartera de Clientes"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                  <circle cx="9" cy="7" r="4" />
                  <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                  <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                </svg>
              </span>
              <span className="cad-nav-label">Clientes</span>
            </NavLink>

            <NavLink
              to="/proyectos"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Gestión de Obras y Proyectos"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                </svg>
              </span>
              <span className="cad-nav-label">Proyectos</span>
            </NavLink>

            <NavLink
              to="/precios"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Comparador de Precios y Proveedores"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" />
                  <line x1="7" y1="7" x2="7.01" y2="7" />
                </svg>
              </span>
              <span className="cad-nav-label">Precios</span>
            </NavLink>

            <NavLink
              to="/presupuestos"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Elaboración de Presupuestos y Partidas"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="16" y1="13" x2="8" y2="13" />
                  <line x1="16" y1="17" x2="8" y2="17" />
                  <line x1="10" y1="9" x2="8" y2="9" />
                </svg>
              </span>
              <span className="cad-nav-label">Presupuestos</span>
            </NavLink>

            {puedeGestionar && (
              <NavLink
                to="/plantillas"
                onClick={closeMenu}
                className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
                title="Catálogo Paramétrico de Plantillas (m²)"
              >
                <span className="cad-nav-icon">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                    <rect x="3" y="3" width="18" height="18" rx="2" />
                    <line x1="3" y1="9" x2="21" y2="9" />
                    <line x1="9" y1="21" x2="9" y2="9" />
                  </svg>
                </span>
                <span className="cad-nav-label">Plantillas</span>
              </NavLink>
            )}

            {puedeGestionar && (
              <NavLink
                to="/finanzas"
                onClick={closeMenu}
                className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
                title="Control de Ingresos y Egresos de Obra"
              >
                <span className="cad-nav-icon">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                    <line x1="12" y1="1" x2="12" y2="23" />
                    <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                  </svg>
                </span>
                <span className="cad-nav-label">Finanzas</span>
              </NavLink>
            )}

            <NavLink
              to="/historial"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Historial de Versiones Inmutables"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <circle cx="12" cy="12" r="10" />
                  <polyline points="12 6 12 12 16 14" />
                </svg>
              </span>
              <span className="cad-nav-label">Historial</span>
            </NavLink>

            <NavLink
              to="/reportes"
              onClick={closeMenu}
              className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
              title="Reportes Ejecutivos en PDF"
            >
              <span className="cad-nav-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <line x1="18" y1="20" x2="18" y2="10" />
                  <line x1="12" y1="20" x2="12" y2="4" />
                  <line x1="6" y1="20" x2="6" y2="14" />
                  <line x1="2" y1="20" x2="22" y2="20" />
                </svg>
              </span>
              <span className="cad-nav-label">Reportes</span>
            </NavLink>

            {esAdmin && (
              <NavLink
                to="/usuarios"
                onClick={closeMenu}
                className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
                title="Administración de Usuarios y Roles"
              >
                <span className="cad-nav-icon">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                    <circle cx="9" cy="7" r="4" />
                    <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
                    <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                  </svg>
                </span>
                <span className="cad-nav-label">Usuarios</span>
              </NavLink>
            )}

            {esAdmin && (
              <NavLink
                to="/auditoria"
                onClick={closeMenu}
                className={({ isActive }) => `cad-nav-item ${isActive ? 'active' : ''}`}
                title="Bitácora de Auditoría Forense"
              >
                <span className="cad-nav-icon">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <path d="M14 2v6h6" />
                    <path d="M16 13H8" />
                    <path d="M16 17H8" />
                    <path d="M10 9H8" />
                  </svg>
                </span>
                <span className="cad-nav-label">Auditoría</span>
              </NavLink>
            )}
          </nav>

          {/* FOOTER DEL SIDEBAR CON BOTÓN DE LOGOUT */}
          <div className="cad-sidebar-footer">
            <button
              type="button"
              onClick={handleLogout}
              className="cad-logout-btn"
              title="Cerrar sesión actual"
            >
              <span className="cad-logout-icon">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                  <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                  <polyline points="16 17 21 12 16 7" />
                  <line x1="21" y1="12" x2="9" y2="12" />
                </svg>
              </span>
              <span className="cad-nav-label">Salir</span>
            </button>
          </div>
        </aside>

        {/* CANVAS DE CONTENIDO PRINCIPAL */}
        <main className="cad-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default Layout;
