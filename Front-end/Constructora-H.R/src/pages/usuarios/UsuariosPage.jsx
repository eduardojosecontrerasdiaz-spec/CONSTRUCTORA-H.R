import { useState, useEffect } from 'react';
import { usuariosService, authService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export function UsuariosPage() {
  const { esAdmin } = useAuth();
  const { showToast } = useToast();

  const [usuarios, setUsuarios] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingUserId, setEditingUserId] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [formNombre, setFormNombre] = useState('');
  const [formApellido, setFormApellido] = useState('');
  const [formCorreo, setFormCorreo] = useState('');
  const [formContrasena, setFormContrasena] = useState('');
  const [formIdRol, setFormIdRol] = useState('');

  const cargarDatos = async () => {
    if (!esAdmin) return;
    setLoading(true);
    setError(null);
    try {
      const [usersData, rolesData] = await Promise.all([
        usuariosService.getAll({ buscar: searchTerm || undefined }),
        authService.getRoles(),
      ]);
      setUsuarios(Array.isArray(usersData) ? usersData : []);
      setRoles(Array.isArray(rolesData) ? rolesData : []);
    } catch (err) {
      setError(err.message || 'Error al consultar lista de usuarios.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (esAdmin) {
      cargarDatos();
    }
  }, [searchTerm, esAdmin]);

  // Verificación estricta de RBAC: Módulo exclusivo para Administrador y Jefe
  if (!esAdmin) {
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
            La administración de usuarios, credenciales y asignación de roles es exclusiva para la Dirección Administrativa del sistema. Su perfil no dispone de privilegios para gestionar usuarios.
          </p>
        </div>
      </div>
    );
  }

  const handleOpenCrear = () => {
    setEditingUserId(null);
    setFormNombre('');
    setFormApellido('');
    setFormCorreo('');
    setFormContrasena('');
    setFormIdRol(roles[0]?.id_rol ? String(roles[0].id_rol) : '');
    setIsModalOpen(true);
  };

  const handleOpenEditar = (u) => {
    setEditingUserId(u.id_usuario);
    setFormNombre(u.nombre || '');
    setFormApellido(u.apellido || '');
    setFormCorreo(u.correo || '');
    setFormContrasena('');
    setFormIdRol(u.id_rol ? String(u.id_rol) : '');
    setIsModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formNombre.trim() || !formApellido.trim() || !formCorreo.trim() || !formIdRol) {
      showToast('Todos los campos marcados son obligatorios.', 'error');
      return;
    }

    if (!editingUserId && (!formContrasena || formContrasena.length < 6)) {
      showToast('La contraseña debe contener al menos 6 caracteres.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      if (editingUserId) {
        const payload = {
          nombre: formNombre.trim(),
          apellido: formApellido.trim(),
          correo: formCorreo.trim(),
          id_rol: parseInt(formIdRol),
        };
        if (formContrasena) {
          payload.contrasena = formContrasena;
        }
        await usuariosService.update(editingUserId, payload);
        showToast('Usuario actualizado exitosamente.', 'success');
      } else {
        await usuariosService.create({
          nombre: formNombre.trim(),
          apellido: formApellido.trim(),
          correo: formCorreo.trim(),
          contrasena: formContrasena,
          id_rol: parseInt(formIdRol),
        });
        showToast('Usuario creado exitosamente con rol asignado.', 'success');
      }

      setIsModalOpen(false);
      cargarDatos();
    } catch (err) {
      showToast(err.message || 'Error al persistir usuario.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleEstado = async (u) => {
    try {
      const nuevoEstado = !u.estado;
      await usuariosService.cambiarEstado(u.id_usuario, nuevoEstado);
      showToast(`Usuario ${nuevoEstado ? 'activado' : 'desactivado'} satisfactoriamente.`, 'success');
      cargarDatos();
    } catch (err) {
      showToast(err.message || 'Error al alternar estado de usuario.', 'error');
    }
  };

  return (
    <div style={{ paddingBottom: '40px' }}>
      {/* BARRA SUPERIOR */}
      <div className="cad-page-topbar">
        <div>
          <div className="cad-page-breadcrumb">
            ADMINISTRACIÓN / CONTROL DE ACCESO (RBAC)
          </div>
          <h1 className="cad-page-title">GESTIÓN DE USUARIOS Y ROLES</h1>
          <p className="cad-page-subtitle">
            Administración institucional de credenciales, roles jerárquicos y control de estado de acceso.
          </p>
        </div>

        <div>
          <button
            type="button"
            className="cad-btn cad-btn-primary"
            onClick={handleOpenCrear}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            <span>Crear Usuario</span>
          </button>
        </div>
      </div>

      {/* FILTRO DE BÚSQUEDA */}
      <div style={{ marginBottom: '16px', display: 'flex', gap: '12px', alignItems: 'center' }}>
        <input
          type="text"
          placeholder="Buscar usuario por nombre o correo..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          style={{
            padding: '8px 12px',
            borderRadius: '4px',
            border: '1px solid #cbd5e1',
            fontSize: '13px',
            width: '320px',
            maxWidth: '100%',
          }}
        />
        <span style={{ fontSize: '12px', color: '#64748b' }}>
          {usuarios.length} cuentas registradas
        </span>
      </div>

      {error && (
        <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '12px 16px', borderRadius: '6px', marginBottom: '16px', fontSize: '13px' }}>
          {error}
        </div>
      )}

      {/* TABLA DE USUARIOS */}
      <div className="cad-panel" style={{ padding: 0, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            Consultando usuarios del sistema...
          </div>
        ) : usuarios.length === 0 ? (
          <div style={{ padding: '48px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
            No se encontraron usuarios coincidentes.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="cad-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12.5px' }}>
              <thead>
                <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left' }}>
                  <th style={{ padding: '10px 14px', width: '50px' }}>#ID</th>
                  <th style={{ padding: '10px 14px' }}>Nombre y Apellido</th>
                  <th style={{ padding: '10px 14px' }}>Correo Electrónico</th>
                  <th style={{ padding: '10px 14px' }}>Rol Asignado</th>
                  <th style={{ padding: '10px 14px', textAlign: 'center', width: '90px' }}>Estado</th>
                  <th style={{ padding: '10px 14px', textAlign: 'right', width: '140px' }}>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {usuarios.map((u) => {
                  const rolNombre = u.rol?.nombre || u.rol_nombre || 'Operador';
                  const esRolAdmin = ['Administrador', 'Jefe'].includes(rolNombre);
                  return (
                    <tr key={u.id_usuario} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '10px 14px', fontFamily: 'monospace', fontWeight: 700, color: '#64748b' }}>
                        #{u.id_usuario}
                      </td>
                      <td style={{ padding: '10px 14px', fontWeight: 600, color: '#0f172a' }}>
                        {u.nombre} {u.apellido}
                      </td>
                      <td style={{ padding: '10px 14px', color: '#334155', fontFamily: 'monospace' }}>
                        {u.correo}
                      </td>
                      <td style={{ padding: '10px 14px' }}>
                        <span
                          style={{
                            background: esRolAdmin ? '#fef3c7' : '#e0f2fe',
                            color: esRolAdmin ? '#92400e' : '#0369a1',
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 700,
                          }}
                        >
                          {rolNombre}
                        </span>
                      </td>
                      <td style={{ padding: '10px 14px', textAlign: 'center' }}>
                        <span
                          style={{
                            background: u.estado ? '#ecfdf5' : '#fee2e2',
                            color: u.estado ? '#166534' : '#b91c1c',
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 700,
                          }}
                        >
                          {u.estado ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td style={{ padding: '10px 14px', textAlign: 'right' }}>
                        <button
                          type="button"
                          onClick={() => handleOpenEditar(u)}
                          style={{ background: 'none', border: 'none', color: '#0284c7', cursor: 'pointer', fontSize: '11.5px', fontWeight: 600, marginRight: '10px' }}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          onClick={() => handleToggleEstado(u)}
                          style={{
                            background: 'none',
                            border: 'none',
                            color: u.estado ? '#b91c1c' : '#166534',
                            cursor: 'pointer',
                            fontSize: '11.5px',
                            fontWeight: 600,
                          }}
                        >
                          {u.estado ? 'Desactivar' : 'Activar'}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* MODAL CREAR / EDITAR */}
      {isModalOpen && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '16px' }}>
          <div className="cad-panel" style={{ width: '480px', maxWidth: '100%', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: '#0f172a', margin: 0 }}>
                {editingUserId ? `EDITAR USUARIO #${editingUserId}` : 'CREAR NUEVO USUARIO'}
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

            <form onSubmit={handleSubmit}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '4px' }}>
                    NOMBRE *
                  </label>
                  <input
                    type="text"
                    value={formNombre}
                    onChange={(e) => setFormNombre(e.target.value)}
                    required
                    style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '4px' }}>
                    APELLIDO *
                  </label>
                  <input
                    type="text"
                    value={formApellido}
                    onChange={(e) => setFormApellido(e.target.value)}
                    required
                    style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                  />
                </div>
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '4px' }}>
                  CORREO ELECTRÓNICO *
                </label>
                <input
                  type="email"
                  value={formCorreo}
                  onChange={(e) => setFormCorreo(e.target.value)}
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '4px' }}>
                  ROL INSTITUCIONAL *
                </label>
                <select
                  value={formIdRol}
                  onChange={(e) => setFormIdRol(e.target.value)}
                  required
                  style={{ width: '100%', padding: '8px 10px', borderRadius: '4px', border: '1px solid #cbd5e1', fontSize: '13px', boxSizing: 'border-box' }}
                >
                  <option value="">Seleccione rol...</option>
                  {roles.map((r) => (
                    <option key={r.id_rol} value={r.id_rol}>
                      {r.nombre} - {r.descripcion}
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 700, color: '#334155', marginBottom: '4px' }}>
                  {editingUserId ? 'NUEVA CONTRASEÑA (Dejar en blanco para mantener actual)' : 'CONTRASEÑA INICIAL *'}
                </label>
                <input
                  type="password"
                  value={formContrasena}
                  onChange={(e) => setFormContrasena(e.target.value)}
                  placeholder={editingUserId ? 'Sin cambios...' : 'Mínimo 6 caracteres'}
                  required={!editingUserId}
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
                >
                  {submitting ? 'Guardando...' : editingUserId ? 'Guardar Cambios' : 'Crear Usuario'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default UsuariosPage;
