import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import './App.css';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Layout } from './components/Layout';
import { ErrorBoundary } from './components/ErrorBoundary';
import { LoginPage } from './pages/auth/LoginPage';
import { ProyectosPage } from './pages/proyectos/ProyectosPage';
import { ClientesPage } from './pages/clientes/ClientesPage';
import { ReportesPage } from './pages/reportes/ReportesPage';
import { PresupuestosPage } from './pages/presupuestos/PresupuestosPage';
import { HistorialPage } from './pages/historial/HistorialPage';
import { PreciosPage } from './pages/precios/PreciosPage';
import { PlantillasPage } from './pages/plantillas/PlantillasPage';
import { FinanzasPage } from './pages/finanzas/FinanzasPage';
import { UsuariosPage } from './pages/usuarios/UsuariosPage';
import { AuditoriaPage } from './pages/auditoria/AuditoriaPage';
import Dashboard from './pages/dashboard/Dashboardpage';

function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              {/* Public login/register route */}
              <Route path="/login" element={<LoginPage />} />

              {/* Protected Routes wrapped in common Layout */}
              <Route
                element={
                  <ProtectedRoute>
                    <Layout />
                  </ProtectedRoute>
                }
              >
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/proyectos" element={<ProyectosPage />} />
                <Route path="/clientes" element={<ClientesPage />} />
                <Route path="/precios" element={<PreciosPage />} />
                <Route path="/presupuestos" element={<PresupuestosPage />} />
                <Route path="/plantillas" element={<PlantillasPage />} />
                <Route path="/finanzas" element={<FinanzasPage />} />
                <Route path="/historial" element={<HistorialPage />} />
                <Route path="/reportes" element={<ReportesPage />} />
                <Route path="/usuarios" element={<UsuariosPage />} />
                <Route path="/auditoria" element={<AuditoriaPage />} />
              </Route>

              {/* Catch-all fallback */}
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
