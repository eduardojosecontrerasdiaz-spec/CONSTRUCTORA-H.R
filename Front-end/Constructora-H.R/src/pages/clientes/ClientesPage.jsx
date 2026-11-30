import { useState, useEffect } from 'react';
import { clientesService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { CadDialog } from '../../components/CadDialog';

export function ClientesPage() {
  const { puedeGestionar, esAdmin } = useAuth();
  const { showToast } = useToast();
  const [clientes, setClientes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [cadDialog, setCadDialog] = useState({
    isOpen: false,
    title: '',
    message: '',
    type: 'confirm',
    confirmText: 'Confirmar',
    onConfirm: () => {},
  });

  const [formData, setFormData] = useState({
    nombre: '',
    telefono: '',
    correo: '',
    ciudad: '',
    direccion: '',
    tipo_documento: 'CC',
    numero_documento: '',
  });

  const cargarClientes = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await clientesService.getAll();
      setClientes(data);
    } catch (err) {
      setError(err.message || 'Error al cargar clientes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargarClientes();
  }, []);

  const handleOpenModal = () => {
    setFormData({
      nombre: '',
      telefono: '',
      correo: '',
      ciudad: '',
      direccion: '',
      tipo_documento: 'CC',
      numero_documento: '',
    });
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.nombre.trim()) {
      showToast('Por favor ingresa el nombre del cliente.', 'error');
      return;
    }
    if (!formData.numero_documento.trim()) {
      showToast('Por favor ingresa el número de documento de identificación.', 'error');
      return;
    }

    try {
      const payload = {
        nombre: formData.nombre.trim(),
        tipo_documento: formData.tipo_documento || 'CC',
        numero_documento: formData.numero_documento.trim(),
        tipo_cliente: formData.tipo_documento === 'NIT' ? 'empresa' : 'persona',
      };
      if (formData.telefono.trim()) payload.telefono = formData.telefono.trim();
      if (formData.correo.trim()) payload.correo = formData.correo.trim();
      if (formData.ciudad.trim()) payload.ciudad = formData.ciudad.trim();
      if (formData.direccion.trim()) payload.direccion = formData.direccion.trim();

      await clientesService.create(payload);
      showToast('¡Cliente registrado exitosamente!', 'success');
      setIsModalOpen(false);
      setFormData({
        nombre: '',
        telefono: '',
        correo: '',
        ciudad: '',
        direccion: '',
        tipo_documento: 'CC',
        numero_documento: '',
      });
      await cargarClientes();
    } catch (err) {
      showToast(`Error al crear cliente: ${err.message}`, 'error');
    }
  };

  const handleToggleEstado = (cliente) => {
    const id = cliente.id_cliente || cliente.id;
    const esActivo = cliente.estado === 'activo';
    const accion = esActivo ? 'desactivar' : 'activar';
    setCadDialog({
      isOpen: true,
      title: `${accion.toUpperCase()} CLIENTE`,
      message: `¿Deseas ${accion} al cliente "${cliente.nombre}"?`,
      type: 'confirm',
      confirmText: esActivo ? 'Desactivar' : 'Activar',
      cancelText: 'Cancelar',
      onConfirm: async () => {
        setCadDialog((prev) => ({ ...prev, isOpen: false }));
        try {
          if (esActivo) {
            await clientesService.desactivar(id);
          } else {
            await clientesService.activar(id);
          }
          showToast(`Cliente ${accion === 'activar' ? 'activado' : 'desactivado'} con éxito.`, 'success');
          await cargarClientes();
        } catch (err) {
          showToast(`Error al ${accion} cliente: ${err.message}`, 'error');
        }
      },
      onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
    });
  };

  const handleDelete = (id, nombreCliente = '') => {
    setCadDialog({
      isOpen: true,
      title: 'ELIMINAR CLIENTE',
      message: `¿Estás seguro de que deseas eliminar al cliente "${nombreCliente || id}"? Si tiene proyectos asociados históricos, la base de datos preservará la integridad referencial.`,
      type: 'confirm',
      confirmText: 'Eliminar Cliente',
      cancelText: 'Cancelar',
      onConfirm: async () => {
        setCadDialog((prev) => ({ ...prev, isOpen: false }));
        try {
          await clientesService.delete(id);
          showToast('Cliente eliminado exitosamente.', 'success');
          await cargarClientes();
        } catch (err) {
          showToast(`Error al eliminar cliente: ${err.message}`, 'error');
        }
      },
      onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
    });
  };

  const filteredClientes = clientes.filter((c) => {
    const term = searchTerm.toLowerCase();
    return (
      (c.nombre && c.nombre.toLowerCase().includes(term)) ||
      (c.correo && c.correo.toLowerCase().includes(term)) ||
      (c.telefono && c.telefono.toLowerCase().includes(term)) ||
      (c.ciudad && c.ciudad.toLowerCase().includes(term))
    );
  });

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADER SECTION */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            INICIO / GESTIÓN DE CLIENTES
          </div>
          <h1 className="cad-page-title">GESTIÓN DE CLIENTES</h1>
          <p className="cad-page-subtitle">
            {loading ? 'Cargando clientes...' : `${filteredClientes.length} clientes registrados`}
          </p>
        </div>

        {puedeGestionar ? (
          <button type="button" className="cad-btn-primary" onClick={handleOpenModal}>
            <span style={{ fontSize: '15px' }}>+</span>
            <span>NUEVO CLIENTE</span>
          </button>
        ) : (
          <div
            style={{
              background: '#f1f5f9',
              border: '1px solid #cbd5e1',
              color: '#475569',
              padding: '7px 14px',
              borderRadius: '6px',
              fontSize: '12.5px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: '#64748b' }}>
              <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
            <span>Modo Consulta (Solo Lectura)</span>
          </div>
        )}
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
          <span>{error} — Mostrando clientes disponibles en memoria.</span>
        </div>
      )}

      {/* SEARCH BOX */}
      <div className="cad-search-card">
        <span className="cad-search-icon" style={{ display: 'flex', alignItems: 'center' }}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
        </span>
        <input
          type="text"
          className="cad-search-input"
          placeholder="Buscar por nombre, email, teléfono o ciudad..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
      </div>

      {/* CLIENTS GRID */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '60px', color: '#64748b' }}>
          Cargando clientes desde el servidor...
        </div>
      ) : filteredClientes.length === 0 ? (
        <div
          className="cad-blueprint-empty-box"
          style={{ padding: '60px 20px', color: '#64748b' }}
        >
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '12px', color: '#94a3b8' }}>
            <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
              <path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
          </div>
          <div style={{ fontWeight: 600, color: '#0f172a', marginBottom: '6px' }}>
            No se encontraron clientes registrados
          </div>
          <div style={{ fontSize: '13px', color: '#64748b', marginBottom: '18px' }}>
            Haz clic en "+ NUEVO CLIENTE" para agregar tu primer cliente al sistema.
          </div>
          <button type="button" className="cad-btn-primary" onClick={handleOpenModal}>
            + NUEVO CLIENTE
          </button>
        </div>
      ) : (
        <div className="cad-clients-grid">
          {filteredClientes.map((cliente, idx) => {
            const initial = cliente.nombre ? cliente.nombre.charAt(0).toUpperCase() : '?';
            const fecha = cliente.fecha_creacion
              ? new Date(cliente.fecha_creacion).toLocaleDateString('es-ES')
              : 'Reciente';

            // Alternating avatar color: orange (#ea580c) or green (#166534)
            const avatarClass = idx % 2 === 0 ? 'cad-avatar-orange' : 'cad-avatar-green';
            const esActivo = cliente.estado !== 'inactivo';

            return (
              <article key={cliente.id_cliente || cliente.id} className="cad-client-card">
                <div className="cad-client-card-top">
                  <div className={`cad-avatar-circle ${avatarClass}`}>{initial}</div>
                  {esAdmin && (
                    <button
                      type="button"
                      onClick={() => handleDelete(cliente.id_cliente || cliente.id, cliente.nombre)}
                      title="Eliminar cliente permanentemente"
                      style={{
                        background: 'none',
                        border: 'none',
                        color: '#94a3b8',
                        cursor: 'pointer',
                        padding: '4px',
                        borderRadius: '4px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        transition: 'color 150ms ease',
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.color = '#ef4444')}
                      onMouseLeave={(e) => (e.currentTarget.style.color = '#94a3b8')}
                      aria-label="Eliminar cliente"
                    >
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <line x1="18" y1="6" x2="6" y2="18" />
                        <line x1="6" y1="6" x2="18" y2="18" />
                      </svg>
                    </button>
                  )}
                </div>

                <h3 className="cad-client-name">{cliente.nombre}</h3>

                <div className="cad-client-rows">
                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <rect x="3" y="4" width="18" height="16" rx="2" />
                        <line x1="7" y1="8" x2="11" y2="8" />
                        <line x1="7" y1="12" x2="17" y2="12" />
                        <line x1="7" y1="16" x2="14" y2="16" />
                      </svg>
                    </span>
                    <span>
                      {cliente.tipo_documento || 'CC'}: {cliente.numero_documento || 'Sin documento'}
                    </span>
                  </div>

                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
                      </svg>
                    </span>
                    <span>{cliente.telefono || 'Sin teléfono'}</span>
                  </div>

                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                        <polyline points="22,6 12,13 2,6" />
                      </svg>
                    </span>
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={cliente.correo}>
                      {cliente.correo || 'Sin correo'}
                    </span>
                  </div>

                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
                        <circle cx="12" cy="10" r="3" />
                      </svg>
                    </span>
                    <span>{cliente.ciudad || 'Ciudad no especificada'}</span>
                  </div>

                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                      </svg>
                    </span>
                    <span>Proyectos: {cliente.total_proyectos ?? 0}</span>
                  </div>

                  <div className="cad-client-row">
                    <span className="cad-client-row-icon" style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                        <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                        <line x1="16" y1="2" x2="16" y2="6" />
                        <line x1="8" y1="2" x2="8" y2="6" />
                        <line x1="3" y1="10" x2="21" y2="10" />
                      </svg>
                    </span>
                    <span>Registrado: {fecha}</span>
                  </div>
                </div>

                <div className="cad-client-divider" />

                <footer className="cad-client-footer">
                  <div>
                    <span style={{ fontSize: '12px', color: '#64748b' }}>Estado: </span>
                    <span
                      style={{
                        color: esActivo ? '#15803d' : '#64748b',
                        fontWeight: 700,
                        fontSize: '12.5px',
                      }}
                    >
                      {esActivo ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>

                  {/* CAD TOGGLE SWITCH (GESTIÓN PARA ADMIN E INGENIERO) */}
                  {puedeGestionar && (
                    <div
                      className="cad-toggle-wrapper"
                      onClick={() => handleToggleEstado(cliente)}
                      title={esActivo ? 'Desactivar cliente' : 'Activar cliente'}
                    >
                      <div className={`cad-toggle-track ${esActivo ? 'active' : ''}`}>
                        <div className="cad-toggle-knob" />
                      </div>
                    </div>
                  )}
                </footer>
              </article>
            );
          })}
        </div>
      )}

      {/* MODAL NUEVO CLIENTE */}
      {isModalOpen && (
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
          onClick={handleCloseModal}
        >
          <div
            style={{
              background: '#ffffff',
              borderRadius: '12px',
              border: '1px solid #cbd5e1',
              boxShadow: '0 10px 25px rgba(0, 0, 0, 0.1)',
              width: 'min(520px, 100%)',
              padding: '24px',
            }}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <div>
                <div style={{ fontSize: '11px', fontFamily: 'monospace', color: '#64748b', letterSpacing: '0.06em' }}>
                  CONSTRUCTORA H.R. / CLIENTES
                </div>
                <h2 style={{ fontSize: '18px', fontWeight: 800, color: '#0f172a', margin: '4px 0 0 0' }}>
                  NUEVO CLIENTE
                </h2>
              </div>
              <button
                type="button"
                onClick={handleCloseModal}
                style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', padding: '4px', display: 'flex' }}
                aria-label="Cerrar modal"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                  Nombre Completo *
                </label>
                <input
                  type="text"
                  name="nombre"
                  value={formData.nombre}
                  onChange={handleChange}
                  placeholder="Ej: Inversiones Los Andes SAC"
                  required
                  autoFocus
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    fontSize: '13px',
                    outline: 'none',
                    boxSizing: 'border-box',
                  }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                    Tipo Doc.
                  </label>
                  <select
                    name="tipo_documento"
                    value={formData.tipo_documento}
                    onChange={handleChange}
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      outline: 'none',
                      backgroundColor: '#ffffff',
                      boxSizing: 'border-box',
                    }}
                  >
                    <option value="CC">CC (Cédula)</option>
                    <option value="NIT">NIT (Empresa)</option>
                    <option value="CE">CE (Extranjería)</option>
                    <option value="PPX">Pasaporte</option>
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                    Número de Documento *
                  </label>
                  <input
                    type="text"
                    name="numero_documento"
                    placeholder="Ej: 1023456789"
                    value={formData.numero_documento}
                    onChange={handleChange}
                    required
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      outline: 'none',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                    Teléfono / Celular
                  </label>
                  <input
                    type="text"
                    name="telefono"
                    placeholder="+57 310 123 4567"
                    value={formData.telefono}
                    onChange={handleChange}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      outline: 'none',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                    Ciudad
                  </label>
                  <input
                    type="text"
                    name="ciudad"
                    placeholder="Cali, Medellín, Bogotá..."
                    value={formData.ciudad}
                    onChange={handleChange}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #cbd5e1',
                      fontSize: '13px',
                      outline: 'none',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '4px' }}>
                  Correo Electrónico
                </label>
                <input
                  type="email"
                  name="correo"
                  placeholder="contacto@empresa.com"
                  value={formData.correo}
                  onChange={handleChange}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    fontSize: '13px',
                    outline: 'none',
                    boxSizing: 'border-box',
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '12px' }}>
                <button type="button" className="cad-btn-outline" onClick={handleCloseModal}>
                  Cancelar
                </button>
                <button type="submit" className="cad-btn-primary" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  <span>Guardar Cliente</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* DIÁLOGO CAD MODAL PARA REEMPLAZAR CONFIRM */}
      <CadDialog
        isOpen={cadDialog.isOpen}
        title={cadDialog.title}
        message={cadDialog.message}
        type={cadDialog.type}
        confirmText={cadDialog.confirmText}
        cancelText={cadDialog.cancelText || 'Cancelar'}
        onConfirm={cadDialog.onConfirm}
        onCancel={cadDialog.onCancel}
      />
    </div>
  );
}

export default ClientesPage;
