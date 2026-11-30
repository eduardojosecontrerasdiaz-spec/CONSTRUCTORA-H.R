import { createContext, useContext, useMemo, useState, useEffect } from 'react';
import { authService } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const savedUser = localStorage.getItem('usuario');
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      return null;
    }
  });

  const [token, setToken] = useState(() => localStorage.getItem('token') || null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token);
    } else {
      localStorage.removeItem('token');
      localStorage.removeItem('usuario');
    }
  }, [token]);

  const login = async (correo, contrasena) => {
    setLoading(true);
    try {
      const res = await authService.login(correo, contrasena);
      setToken(res.token);
      setUser(res.usuario);
      localStorage.setItem('token', res.token);
      localStorage.setItem('usuario', JSON.stringify(res.usuario));
      return res;
    } finally {
      setLoading(false);
    }
  };

  const register = async (datos) => {
    setLoading(true);
    try {
      const res = await authService.register(datos);
      setToken(res.token);
      setUser(res.usuario);
      localStorage.setItem('token', res.token);
      localStorage.setItem('usuario', JSON.stringify(res.usuario));
      return res;
    } finally {
      setLoading(false);
    }
  };

  const loginWithGoogle = async (datosGoogle) => {
    setLoading(true);
    try {
      const res = await authService.loginGoogle(datosGoogle);
      setToken(res.token);
      setUser(res.usuario);
      localStorage.setItem('token', res.token);
      localStorage.setItem('usuario', JSON.stringify(res.usuario));
      return res;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('usuario');
  };

  const rolNormalizado = (user?.rol || '').toLowerCase().trim();
  const esAdmin = ['administrador', 'jefe', 'admin'].some((r) => rolNormalizado.includes(r));
  const esIngeniero = !esAdmin && ['ingeniero', 'supervisor', 'ing'].some((r) => rolNormalizado.includes(r));
  const esOperador = !esAdmin && !esIngeniero; // Si no es admin ni ingeniero, es operador/consulta
  const puedeGestionar = esAdmin || esIngeniero;
  const puedeEliminar = esAdmin;
  const puedeAprobarPresupuesto = esAdmin;

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      isAuthenticated: Boolean(token && user),
      rol: user?.rol || 'Operador',
      esAdmin,
      esIngeniero,
      esOperador,
      puedeGestionar,
      puedeEliminar,
      puedeAprobarPresupuesto,
      login,
      register,
      loginWithGoogle,
      logout,
    }),
    [user, token, loading, esAdmin, esIngeniero, esOperador, puedeGestionar, puedeEliminar, puedeAprobarPresupuesto]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth debe ser utilizado dentro de un AuthProvider');
  }
  return context;
}
