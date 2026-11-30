import { useState, useEffect } from 'react';
import { proyectosService, clientesService, usuariosService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { CadDialog } from '../../components/CadDialog';

export function ProyectosPage() {
  const { user, puedeGestionar, esAdmin } = useAuth();
  const { showToast } = useToast();

  const [proyectos, setProyectos] = useState([]);
  const [clientes, setClientes] = useState([]);
  const [usuarios, setUsuarios] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterEstado, setFilterEstado] = useState('todos');

  const [cadDialog, setCadDialog] = useState({
    isOpen: false,
    title: '',
    message: '',
    type: 'confirm',
    confirmText: 'Confirmar',
    onConfirm: () => {},
  });

  // Modal Nuevo / Editar Proyecto
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingProyectoId, setEditingProyectoId] = useState(null);
  const [formData, setFormData] = useState({
    nombre: '',
    id_cliente: '',
    cliente: '',
    id_usuario: '',
    ubicacion: '',
    area_m2: '',
    estado: 'activo',
    descripcion: '',
  });

  const cargarDatos = async () => {
    try {
      setLoading(true);
      setError(null);
      const peticiones = [
        proyectosService.getAll(),
        clientesService.getAll().catch(() => []),
        usuariosService.getAll().catch(() => []),
      ];

      const [proyData, cliData, usrData] = await Promise.all(peticiones);
      setProyectos(proyData || []);
      setClientes(cliData || []);
      if (usrData) {
        setUsuarios(usrData);
      }
    } catch (err) {
      setError(err.message || 'Error al cargar datos');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargarDatos();
  }, []);

  const handleOpenModal = () => {
    const primerCli = clientes.length > 0 ? clientes[0] : null;
    setEditingProyectoId(null);
    setFormData({
      nombre: '',
      id_cliente: primerCli ? primerCli.id_cliente : '',
      cliente: primerCli ? primerCli.nombre : '',
      id_usuario: '',
      ubicacion: '',
      area_m2: '',
      estado: 'activo',
      descripcion: '',
    });
    setIsModalOpen(true);
  };

  const handleOpenEditModal = (proy) => {
    setEditingProyectoId(proy.id_proyecto);
    setFormData({
      nombre: proy.nombre || '',
      id_cliente: proy.id_cliente || '',
      cliente: proy.cliente_nombre || proy.cliente || '',
      id_usuario: proy.id_usuario || '',
      ubicacion: proy.ubicacion || '',
      area_m2: proy.area_m2 || '',
      estado: proy.estado || 'activo',
      descripcion: proy.descripcion || '',
    });
    setIsModalOpen(true);
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleClienteChange = (e) => {
    const selectedId = e.target.value;
    const selectedCli = clientes.find((c) => String(c.id_cliente) === String(selectedId));
    setFormData((prev) => ({
      ...prev,
      id_cliente: selectedId ? Number(selectedId) : '',
      cliente: selectedCli ? selectedCli.nombre : '',
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.nombre.trim()) {
      showToast('Por favor ingresa el nombre del proyecto.', 'error');
      return;
    }
    if (!formData.id_cliente && !formData.cliente.trim()) {
      showToast('Por favor selecciona un cliente registrado para este proyecto.', 'error');
      return;
    }

    try {
      const payload = {
        nombre: formData.nombre.trim(),
        ubicacion: formData.ubicacion.trim(),
        estado: formData.estado || 'activo',
        descripcion: formData.descripcion.trim(),
        area_m2: formData.area_m2 ? Number(formData.area_m2) : 0,
      };
      if (formData.id_cliente) {
        payload.id_cliente = Number(formData.id_cliente);
      }
      if (formData.cliente) {
        payload.cliente = formData.cliente;
      }
      if (formData.id_usuario) {
        payload.id_usuario = Number(formData.id_usuario);
      }

      if (editingProyectoId) {
        await proyectosService.update(editingProyectoId, payload);
        showToast('¡Proyecto actualizado exitosamente!', 'success');
      } else {
        await proyectosService.create(payload);
        showToast('¡Proyecto creado exitosamente!', 'success');
      }
      setIsModalOpen(false);
      setEditingProyectoId(null);
      await cargarDatos();
    } catch (err) {
      showToast(`Error con el proyecto: ${err.message}`, 'error');
    }
  };

  const handleDelete = (id, nombreProyecto = '') => {
    setCadDialog({
      isOpen: true,
      title: 'DAR DE BAJA PROYECTO',
      message: `¿Deseas dar de baja el proyecto "${nombreProyecto || id}"? Si cuenta con presupuestos asociados, el sistema protegerá la integridad histórica aplicando desactivación lógica.`,
      type: 'confirm',
      confirmText: 'Confirmar Baja',
      cancelText: 'Cancelar',
      onConfirm: async () => {
        setCadDialog((prev) => ({ ...prev, isOpen: false }));
        try {
          await proyectosService.delete(id);
          showToast('Proyecto dado de baja exitosamente.', 'success');
          await cargarDatos();
        } catch (err) {
          showToast(`Error con el proyecto: ${err.message}`, 'error');
        }
      },
      onCancel: () => setCadDialog((prev) => ({ ...prev, isOpen: false })),
    });
  };

  const filteredProyectos = proyectos.filter((p) => {
    const matchesSearch =
      p.nombre.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (p.cliente && p.cliente.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (p.ubicacion && p.ubicacion.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesEstado =
      filterEstado === 'todos' ||
      (p.estado && p.estado.toLowerCase() === filterEstado.toLowerCase());

    return matchesSearch && matchesEstado;
  });

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* HEADING ACTIONS */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            PROYECTOS & CÁLCULOS / GESTIÓN DE OBRAS
          </div>
          <h1 className="cad-page-title">GESTIÓN DE PROYECTOS</h1>
          <p className="cad-page-subtitle">
            {loading ? 'Cargando proyectos...' : `${filteredProyectos.length} proyectos encontrados`}
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
          {puedeGestionar ? (
            <button type="button" className="cad-btn-primary" onClick={handleOpenModal}>
              <span>+</span>
              <span>NUEVO PROYECTO</span>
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
      </div>

      {error && (
        <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '12px 16px', borderRadius: '8px', marginBottom: '16px', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <span>{error}</span>
        </div>
      )}

      {/* FILTERS */}
      <div style={{ display: 'flex', gap: '16px', marginBottom: '24px', flexWrap: 'wrap' }}>
        <div className="cad-search-card" style={{ flex: 1, minWidth: '280px', marginBottom: 0 }}>
          <span className="cad-search-icon" style={{ display: 'flex', alignItems: 'center' }}>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </span>
          <input
            type="text"
            className="cad-search-input"
            placeholder="Buscar por nombre, cliente o ubicación..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div style={{ minWidth: '200px' }}>
          <select
            value={filterEstado}
            onChange={(e) => setFilterEstado(e.target.value)}
            style={{
              width: '100%',
              height: '42px',
              padding: '0 12px',
              borderRadius: '8px',
              border: '1px solid #cbd5e1',
              backgroundColor: '#ffffff',
              fontSize: '13px',
              outline: 'none',
            }}
          >
            <option value="todos">Todos los estados</option>
            <option value="activo">Activo</option>
            <option value="por-confirmar">Por Confirmar</option>
            <option value="aprobado">Aprobado</option>
            <option value="completado">Completado</option>
          </select>
        </div>
      </div>

      {/* PROJECT CARDS */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>Cargando proyectos...</div>
      ) : filteredProyectos.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
          No se encontraron proyectos. Haz clic en "+ Nuevo Proyecto" para registrar el primero.
        </div>
      ) : (
        <div className="project-cards">
          {filteredProyectos.map((proy) => {
            const fecha = proy.fecha_creacion
              ? new Date(proy.fecha_creacion).toLocaleDateString('es-ES')
              : 'Reciente';

            const esActivo = proy.estado?.toLowerCase() === 'activo';

            return (
              <article key={proy.id_proyecto} className="project-card">
                <div className="project-card__body">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className={`status ${esActivo ? 'active-status' : 'pending-status'}`}>
                      <span style={{ display: 'inline-block', width: '6px', height: '6px', borderRadius: '50%', backgroundColor: esActivo ? '#166534' : '#c2410c', marginRight: '6px' }} />
                      {proy.estado || 'Activo'}
                    </span>
                    <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                      {esAdmin && (
                        <button
                          type="button"
                          onClick={() => handleOpenEditModal(proy)}
                          title="Reasignar supervisor o editar proyecto"
                          style={{
                            background: '#E8F5EE',
                            border: '1px solid #C3E6D2',
                            color: '#2D5A33',
                            borderRadius: '4px',
                            padding: '3px 8px',
                            fontSize: '11px',
                            fontWeight: 600,
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px',
                          }}
                        >
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <circle cx="12" cy="12" r="3" />
                            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
                          </svg>
                          <span>Asignar</span>
                        </button>
                      )}
                      {esAdmin && (
                        <button
                          type="button"
                          onClick={() => handleDelete(proy.id_proyecto, proy.nombre)}
                          title="Eliminar proyecto permanentemente"
                          style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', padding: '3px', display: 'flex' }}
                          aria-label="Eliminar proyecto"
                        >
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <line x1="18" y1="6" x2="6" y2="18" />
                            <line x1="6" y1="6" x2="18" y2="18" />
                          </svg>
                        </button>
                      )}
                    </div>
                  </div>

                  <h3 style={{ marginTop: '8px' }}>{proy.nombre}</h3>
                  <p className="client">
                    Cliente: <strong>{proy.cliente_relacion?.nombre || proy.cliente || 'Sin cliente asignado'}</strong>
                    {proy.cliente_relacion?.numero_documento && (
                      <span style={{ fontSize: '11px', color: '#64748b', marginLeft: '6px' }}>
                        ({proy.cliente_relacion.tipo_documento || 'Doc'}: {proy.cliente_relacion.numero_documento})
                      </span>
                    )}
                  </p>

                  <p style={{ fontSize: '12px', color: '#334155', margin: '4px 0 10px 0', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" style={{ color: '#2D5A33' }}>
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                      <circle cx="12" cy="7" r="4" />
                    </svg>
                    <span>Responsable:</span>
                    <strong>{proy.usuario_responsable || proy.usuario_relacion?.nombre || 'Juan Rodríguez (Admin)'}</strong>
                    {proy.usuario_rol && (
                      <span style={{ background: '#E8F5EE', color: '#2D5A33', padding: '1px 6px', borderRadius: '4px', fontSize: '10px', fontWeight: 600 }}>
                        {proy.usuario_rol}
                      </span>
                    )}
                  </p>

                  <dl className="project-card__details">
                    <div>
                      <dt>Ubicación:</dt>
                      <dd>{proy.ubicacion || 'No especificada'}</dd>
                    </div>
                    <div>
                      <dt>Área de trabajo:</dt>
                      <dd style={{ fontWeight: 600, color: '#0f172a' }}>
                        {proy.area_m2 && proy.area_m2 > 0 ? `${proy.area_m2} m²` : 'Sin definir'}
                      </dd>
                    </div>
                    <div>
                      <dt>Presupuestos:</dt>
                      <dd>{proy.total_presupuestos ?? 0}</dd>
                    </div>
                  </dl>

                  {proy.descripcion && (
                    <p style={{ fontSize: '12px', color: '#64748b', marginTop: '8px' }}>
                      {proy.descripcion}
                    </p>
                  )}
                </div>

                <footer className="project-card__footer">
                  Registrado: {fecha}
                </footer>
              </article>
            );
          })}
        </div>
      )}

      {/* MODAL NUEVO / EDITAR PROYECTO */}
      {isModalOpen && (
        <div className="figma-modal-backdrop" onClick={() => setIsModalOpen(false)}>
          <div className="figma-modal-box" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <h2 className="figma-modal-title">
              {editingProyectoId ? 'EDITAR / ASIGNAR PROYECTO' : 'NUEVO PROYECTO'}
            </h2>

            <form onSubmit={handleSubmit} className="figma-modal-form">
              <div className="figma-form-field">
                <label htmlFor="nombre">Nombre de la Obra / Proyecto *</label>
                <input
                  type="text"
                  id="nombre"
                  name="nombre"
                  placeholder="Ej: Remodelación Oficinas Miraflores"
                  value={formData.nombre}
                  onChange={handleChange}
                  required
                  autoFocus
                />
              </div>

              <div className="figma-form-field">
                <label htmlFor="id_cliente">Cliente Asociado *</label>
                {clientes.length > 0 ? (
                  <select
                    id="id_cliente"
                    name="id_cliente"
                    value={formData.id_cliente}
                    onChange={handleClienteChange}
                    required
                  >
                    <option value="">Selecciona un cliente...</option>
                    {clientes.map((c) => (
                      <option key={c.id_cliente} value={c.id_cliente}>
                        {c.nombre} ({c.tipo_documento || 'CC'}: {c.numero_documento || 'S/D'})
                      </option>
                    ))}
                  </select>
                ) : (
                  <p style={{ color: '#ef4444', fontSize: '13px' }}>
                    No hay clientes registrados. Primero crea un cliente en el módulo de Clientes.
                  </p>
                )}
              </div>

              {/* ASIGNACIÓN DE RESPONSABLE (SOLO ADMIN / JEFE) */}
              {esAdmin && (
                <div className="figma-form-field">
                  <label htmlFor="id_usuario" style={{ fontWeight: 600, color: '#0369a1', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                      <circle cx="12" cy="7" r="4" />
                    </svg>
                    <span>Supervisor / Responsable Asignado</span>
                  </label>
                  <select
                    id="id_usuario"
                    name="id_usuario"
                    value={formData.id_usuario}
                    onChange={handleChange}
                    style={{ border: '2px solid #bae6fd', background: '#f0f9ff' }}
                  >
                    <option value="">-- Creador actual ({user?.nombre || 'Administrador'}) --</option>
                    {usuarios.map((u) => (
                      <option key={u.id_usuario} value={u.id_usuario}>
                        {u.nombre} {u.apellido || ''} ({u.rol || 'Sin rol'}) — {u.correo}
                      </option>
                    ))}
                  </select>
                  <small style={{ fontSize: '11px', color: '#64748b', marginTop: '3px', display: 'block' }}>
                    El supervisor o ingeniero seleccionado tendrá acceso a este proyecto para elaborar sus presupuestos.
                  </small>
                </div>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div className="figma-form-field">
                  <label htmlFor="area_m2">Área de Trabajo (m²)</label>
                  <input
                    type="number"
                    id="area_m2"
                    name="area_m2"
                    placeholder="Ej: 85.5"
                    step="0.01"
                    min="0"
                    value={formData.area_m2}
                    onChange={handleChange}
                  />
                </div>

                <div className="figma-form-field">
                  <label htmlFor="estado">Estado Inicial</label>
                  <select id="estado" name="estado" value={formData.estado} onChange={handleChange}>
                    <option value="activo">Activo</option>
                    <option value="por-confirmar">Por Confirmar</option>
                    <option value="aprobado">Aprobado</option>
                  </select>
                </div>
              </div>

              <div className="figma-form-field">
                <label htmlFor="ubicacion">Ubicación / Dirección</label>
                <input
                  type="text"
                  id="ubicacion"
                  name="ubicacion"
                  placeholder="Ej: Av. Benavides 1240, Lima"
                  value={formData.ubicacion}
                  onChange={handleChange}
                />
              </div>

              <div className="figma-form-field">
                <label htmlFor="descripcion">Descripción / Notas</label>
                <textarea
                  id="descripcion"
                  name="descripcion"
                  rows={3}
                  placeholder="Detalles de la obra, metrajes, condiciones..."
                  value={formData.descripcion}
                  onChange={handleChange}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    fontFamily: 'inherit',
                  }}
                />
              </div>

              <div className="figma-modal-actions">
                <button type="button" className="figma-btn-cancel" onClick={() => setIsModalOpen(false)}>
                  Cancelar
                </button>
                <button type="submit" className="figma-btn-submit">
                  {editingProyectoId ? 'Guardar Cambios' : 'Crear Proyecto'}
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

export default ProyectosPage;
