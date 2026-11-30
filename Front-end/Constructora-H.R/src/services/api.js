const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

function getToken() {
  return localStorage.getItem('token');
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const config = {
    ...options,
    headers,
  };

  try {
    const response = await fetch(url, config);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      if (response.status === 401) {
        localStorage.removeItem('token');
        localStorage.removeItem('usuario');
        window.dispatchEvent(new Event('auth:unauthorized'));
      }
      const errorMsg = data.error || data.mensaje || `Error HTTP ${response.status}`;
      throw new Error(errorMsg);
    }

    return data;
  } catch (error) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('No se pudo conectar con el servidor backend. Verifica que esté ejecutándose en http://127.0.0.1:8000.');
    }
    throw error;
  }
}

export const api = {
  get: (endpoint, options) => request(endpoint, { method: 'GET', ...options }),
  post: (endpoint, body, options) =>
    request(endpoint, { method: 'POST', body: JSON.stringify(body), ...options }),
  put: (endpoint, body, options) =>
    request(endpoint, { method: 'PUT', body: JSON.stringify(body), ...options }),
  patch: (endpoint, body, options) =>
    request(endpoint, { method: 'PATCH', body: body ? JSON.stringify(body) : undefined, ...options }),
  delete: (endpoint, options) => request(endpoint, { method: 'DELETE', ...options }),
};

// SERVICIOS POR DOMINIO

export const authService = {
  login: (correo, contrasena) => api.post('/auth/login', { correo, contrasena }),
  register: (datos) => api.post('/auth/register', datos),
  loginGoogle: (datos) => api.post('/auth/google', datos),
  getRoles: () => api.get('/auth/roles'),
  getPerfil: () => api.get('/auth/perfil'),
  solicitarRecuperacion: (correo) => api.post('/auth/recuperar-contrasena', { correo }),
  verificarCodigo: (correo, codigo) => api.post('/auth/verificar-codigo', { correo, codigo }),
  restablecerContrasena: (correo, codigo, nueva_contrasena) =>
    api.post('/auth/restablecer-contrasena', { correo, codigo, nueva_contrasena }),
};

export const proyectosService = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return api.get(`/proyectos${query ? `?${query}` : ''}`);
  },
  getById: (id) => api.get(`/proyectos/${id}`),
  create: (datos) => api.post('/proyectos', datos),
  update: (id, datos) => api.put(`/proyectos/${id}`, datos),
  desactivar: (id) => api.patch(`/proyectos/${id}/desactivar`),
  delete: (id) => api.delete(`/proyectos/${id}`),
  calcularMateriales: (datos) => api.post('/proyectos/calcular-materiales', datos),
  calcularMaterialesProyecto: (idProyecto, datos) =>
    api.post(`/proyectos/${idProyecto}/calcular-materiales`, datos),
};

export const clientesService = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return api.get(`/clientes${query ? `?${query}` : ''}`);
  },
  getById: (id) => api.get(`/clientes/${id}`),
  create: (datos) => api.post('/clientes', datos),
  update: (id, datos) => api.put(`/clientes/${id}`, datos),
  desactivar: (id) => api.patch(`/clientes/${id}/desactivar`),
  activar: (id) => api.patch(`/clientes/${id}/activar`),
  delete: (id) => api.delete(`/clientes/${id}`),
};

export const materialesService = {
  getAll: (buscar = '') => api.get(`/materiales${buscar ? `?buscar=${encodeURIComponent(buscar)}` : ''}`),
  getById: (id) => api.get(`/materiales/${id}`),
  create: (datos) => api.post('/materiales', datos),
  update: (id, datos) => api.put(`/materiales/${id}`, datos),
  delete: (id) => api.delete(`/materiales/${id}`),
  guardarDesdeTienda: (datos) => api.post('/insumos/desde-tienda', datos),
};

export const presupuestosService = {
  getAll: () => api.get('/presupuestos'),
  getByProyecto: (idProyecto) => api.get(`/proyectos/${idProyecto}/presupuestos`),
  getById: (id) => api.get(`/presupuestos/${id}`),
  create: (idProyecto, datos) => api.post(`/proyectos/${idProyecto}/presupuestos`, datos),
  actualizarEstado: (idPresupuesto, estado, motivoRechazo = '') =>
    api.patch(`/presupuestos/${idPresupuesto}/estado`, { estado, motivo_rechazo: motivoRechazo }),
  addDetalle: (idPresupuesto, detalle) => api.post(`/presupuestos/${idPresupuesto}/detalles`, detalle),
  actualizarDetalle: (idPresupuesto, idDetalle, datos) =>
    api.put(`/presupuestos/${idPresupuesto}/detalles/${idDetalle}`, datos),
  eliminarDetalle: (idPresupuesto, idDetalle) =>
    api.delete(`/presupuestos/${idPresupuesto}/detalles/${idDetalle}`),
  crearVersion: (idPresupuesto, motivo = '') => api.post(`/presupuestos/${idPresupuesto}/versiones`, { motivo }),
  getVersiones: (idPresupuesto) => api.get(`/presupuestos/${idPresupuesto}/versiones`),
  calcularMateriales: (datos) => api.post('/presupuestos/calcular-materiales', datos),
  crearConDetalles: (datos) => api.post('/presupuestos/crear-con-detalles', datos),
};

export const plantillasService = {
  getAll: (incluirInactivas = false) => api.get(`/plantillas${incluirInactivas ? '?todas=true' : ''}`),
  getById: (id) => api.get(`/plantillas/${id}`),
  create: (datos) => api.post('/plantillas', datos),
  update: (id, datos) => api.put(`/plantillas/${id}`, datos),
  cambiarEstado: (id, estado) => api.patch(`/plantillas/${id}/estado`, { estado }),
  addDetalle: (idPlantilla, datos) => api.post(`/plantillas/${idPlantilla}/detalles`, datos),
  deleteDetalle: (idPlantilla, idDetalle) => api.delete(`/plantillas/${idPlantilla}/detalles/${idDetalle}`),
};

export const preciosService = {
  getResumen: () => api.get('/precios/resumen'),
  getHistorialMaterial: (idMaterial) => api.get(`/precios/materiales/${idMaterial}/historial`),
  actualizarPrecios: (proveedor = 'easy_colombia') =>
    api.post(`/precios/actualizar?proveedor=${encodeURIComponent(proveedor)}`),
  buscarVivo: (termino) => api.get(`/precios/buscar-vivo?q=${encodeURIComponent(termino)}`),
};

export const dashboardService = {
  getStats: () => api.get('/reportes/dashboard'),
  getResumen: () => api.get('/reportes/resumen'),
};

export const usuariosService = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return api.get(`/usuarios${query ? `?${query}` : ''}`);
  },
  getById: (id) => api.get(`/usuarios/${id}`),
  create: (datos) => api.post('/usuarios', datos),
  update: (id, datos) => api.put(`/usuarios/${id}`, datos),
  cambiarEstado: (id, estado) => api.patch(`/usuarios/${id}/estado`, { estado }),
};

export const ingresosService = {
  getAll: (idProyecto = null) =>
    api.get(idProyecto ? `/proyectos/${idProyecto}/ingresos` : '/ingresos'),
  create: (idProyecto, datos) =>
    api.post(`/proyectos/${idProyecto}/ingresos`, datos),
};

export const egresosService = {
  getAll: (idProyecto = null) =>
    api.get(idProyecto ? `/proyectos/${idProyecto}/egresos` : '/egresos'),
  create: (idProyecto, datos) =>
    api.post(`/proyectos/${idProyecto}/egresos`, datos),
};

export const auditoriaService = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return api.get(`/auditoria${query ? `?${query}` : ''}`);
  },
  getById: (id) => api.get(`/auditoria/${id}`),
};

export const notificacionesService = {
  getAll: (soloNoLeidas = false) => api.get(`/notificaciones${soloNoLeidas ? '?no_leidas=true' : ''}`),
  getConteoNoLeidas: () => api.get('/notificaciones/no-leidas/conteo'),
  marcarLeida: (id) => api.post(`/notificaciones/${id}/leer`),
  marcarTodasLeidas: () => api.post('/notificaciones/marcar-todas'),
};
