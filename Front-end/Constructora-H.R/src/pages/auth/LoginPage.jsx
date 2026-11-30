import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/api';

export function LoginPage() {
  const [isRegistering, setIsRegistering] = useState(false);
  const [isRecovering, setIsRecovering] = useState(false);
  const [recoveryStep, setRecoveryStep] = useState(1);
  const [recoveryEmail, setRecoveryEmail] = useState('');
  const [recoveryCode, setRecoveryCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [selectedRole, setSelectedRole] = useState(null);
  const navigate = useNavigate();
  const { login, register, loginWithGoogle } = useAuth();

  const fillDemo = (email, pass, roleKey) => {
    setLoginEmail(email);
    setLoginPassword(pass);
    setSelectedRole(roleKey);
    setError(null);
  };

  // Google Identity Services nativo si se configura VITE_GOOGLE_CLIENT_ID
  useEffect(() => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
    if (clientId && window.google?.accounts?.id) {
      try {
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: async (response) => {
            if (response.credential) {
              setLoading(true);
              setError(null);
              try {
                await loginWithGoogle({ credential: response.credential });
                navigate('/dashboard', { replace: true });
              } catch (err) {
                setError(err.message || 'Error al autenticar con Google');
              } finally {
                setLoading(false);
              }
            }
          },
        });
      } catch (e) {
        console.warn('Google Identity Services no inicializado:', e);
      }
    }
  }, [loginWithGoogle, navigate]);

  const switchMode = (event) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setIsRegistering((currentMode) => !currentMode);
  };

  const handleLogin = async (event) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setLoading(true);

    const formData = new FormData(event.currentTarget);
    const username = (loginEmail || formData.get('username'))?.toString().trim();
    const password = (loginPassword || formData.get('password'))?.toString();

    try {
      await login(username, password);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Error al iniciar sesión. Verifique sus credenciales.');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (event) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setLoading(true);

    const formData = new FormData(event.currentTarget);
    const username = formData.get('username')?.toString().trim();
    const email = formData.get('email')?.toString().trim();
    const password = formData.get('password')?.toString();

    try {
      await register({ username, email, password });
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Error al registrar la cuenta.');
    } finally {
      setLoading(false);
    }
  };

  const handleSolicitarRecuperacion = async (event) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);
    const emailAUsar = recoveryEmail.trim();
    if (!emailAUsar) {
      setError('Debe ingresar un correo electrónico válido.');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.solicitarRecuperacion(emailAUsar);
      setSuccessMsg(
        res.mensaje ||
          'Solicitud registrada. Por seguridad, contacte al Administrador del sistema para recibir su código de 6 dígitos.'
      );
      setRecoveryStep(2);
    } catch (err) {
      setError(err.message || 'Error al procesar la solicitud de recuperación.');
    } finally {
      setLoading(false);
    }
  };

  const handleRestablecerContrasena = async (event) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);

    const emailAUsar = recoveryEmail.trim();
    const codigoAUsar = recoveryCode.trim();

    if (!emailAUsar) {
      setError('El correo electrónico es requerido.');
      return;
    }
    if (!codigoAUsar || codigoAUsar.length !== 6) {
      setError('El código de verificación temporal debe contener exactamente 6 dígitos numéricos.');
      return;
    }
    if (newPassword.length < 6) {
      setError('La nueva contraseña debe tener al menos 6 caracteres.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('Las contraseñas ingresadas no coinciden.');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.restablecerContrasena(emailAUsar, codigoAUsar, newPassword);
      setSuccessMsg(
        res.mensaje || 'Contraseña restablecida exitosamente. Inicie sesión con su nueva clave.'
      );
      setIsRecovering(false);
      setRecoveryStep(1);
      setLoginEmail(emailAUsar);
      setLoginPassword('');
      setRecoveryCode('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err.message || 'Error al restablecer la contraseña.');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleClick = () => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
    if (clientId && window.google?.accounts?.id) {
      window.google.accounts.id.prompt();
    } else {
      setError('El inicio de sesión seguro con Google requiere configurar VITE_GOOGLE_CLIENT_ID en el archivo .env.');
    }
  };

  return (
    <main className="cad-auth-viewport">
      <div className="cad-auth-layout">
        {/* =========================================================
            LADO IZQUIERDO: HERO DE INGENIERÍA & PLANO ARQUITECTÓNICO
            ========================================================= */}
        <section className="cad-auth-hero" aria-label="Información del Sistema">
          <div className="cad-auth-brand-row">
            <img
              src="/logo.png"
              alt="Construindustria H.R."
              className="cad-auth-brand-logo"
            />
            <div>
              <div className="cad-auth-brand-title">CONSTRUINDUSTRIA HR</div>
              <div className="cad-auth-brand-subtitle">TERMINAL DE ESTIMACIÓN & CAD-OS</div>
            </div>
          </div>

          <div className="cad-auth-telemetry-tag">
            <span className="cad-auth-pulse-dot" />
            <span>SISTEMA EN LÍNEA • TERMINAL DE ACCESO v2.4</span>
          </div>

          <h1 className="cad-auth-hero-title">
            {isRecovering ? 'Recuperación de Acceso' : isRegistering ? 'Crear Registro de Usuario' : '¡Hola, Bienvenido!'}
          </h1>
          <div className="cad-auth-title-accent" />

          <p className="cad-auth-hero-desc">
            Terminal de ingeniería y gestión de presupuestos. Control de cómputos métricos,
            comparativas de precios multitienda y auditoría de proyectos en tiempo real.
          </p>

          {/* Plano Vectorial Esquema CAD de Nave Industrial y Grúa */}
          <div className="cad-auth-blueprint-stage">
            <CADBlueprintIllustration />
          </div>

          <div className="cad-auth-footer-meta">
            ESTACIÓN DE CONTROL DE OBRAS • CONECTIVIDAD: ACTIVA • COD: 1001853
          </div>
        </section>

        {/* =========================================================
            LADO DERECHO: TERMINAL FLOTANTE DE AUTENTICACIÓN
            ========================================================= */}
        <section className="cad-auth-card" aria-label="Terminal de Acceso">
          {/* Hexágono Insignia CAD */}
          <CADHexBadge />

          <h2 className="cad-auth-card-title">
            {isRecovering ? 'RECUPERACIÓN ASISTIDA' : isRegistering ? 'REGISTRO DE USUARIO' : 'ACCESO AL SISTEMA'}
          </h2>
          <p className="cad-auth-card-subtitle">
            {isRecovering
              ? 'Restablecimiento de credenciales con validación técnica del Administrador'
              : isRegistering
              ? 'Complete los datos técnicos para dar de alta su cuenta'
              : 'Inicie sesión para acceder a la plataforma'}
          </p>

          {/* ALERTAS SIN EMOJIS */}
          {error && (
            <div
              style={{
                background: '#fef2f2',
                color: '#991b1b',
                padding: '10px 14px',
                borderRadius: '6px',
                fontSize: '12.5px',
                marginBottom: '16px',
                border: '1px solid #fecaca',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
              role="alert"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div
              style={{
                background: '#f0fdf4',
                color: '#166534',
                padding: '10px 14px',
                borderRadius: '6px',
                fontSize: '12.5px',
                marginBottom: '16px',
                border: '1px solid #bbf7d0',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
              role="status"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M20 6L9 17l-5-5" />
              </svg>
              <span>{successMsg}</span>
            </div>
          )}

          {isRecovering ? (
            <form
              className="cad-auth-form"
              onSubmit={recoveryStep === 1 ? handleSolicitarRecuperacion : handleRestablecerContrasena}
            >
              {recoveryStep === 1 ? (
                <>
                  <div className="cad-auth-field">
                    <label className="cad-auth-label" htmlFor="recovery-email">
                      Correo Electrónico Registrado
                    </label>
                    <div className="cad-auth-input-wrap">
                      <span className="cad-auth-input-icon">
                        <MailIcon />
                      </span>
                      <input
                        id="recovery-email"
                        type="email"
                        className="cad-auth-input"
                        placeholder="usuario@constructora-hr.com"
                        value={recoveryEmail}
                        onChange={(e) => setRecoveryEmail(e.target.value)}
                        required
                      />
                    </div>
                    <span style={{ fontSize: '11px', color: '#64748b', marginTop: '5px', display: 'block', lineHeight: '1.4' }}>
                      Se generará una notificación interna al Administrador del sistema con un código temporal de 6 dígitos.
                    </span>
                  </div>

                  <button className="cad-auth-submit-btn" type="submit" disabled={loading}>
                    {loading ? 'PROCESANDO...' : 'SOLICITAR CÓDIGO AL ADMINISTRADOR'}
                  </button>

                  <div style={{ textAlign: 'center', marginTop: '12px' }}>
                    <button
                      type="button"
                      className="cad-auth-switch-btn"
                      style={{ fontSize: '12px', color: '#0284c7' }}
                      onClick={() => {
                        setError(null);
                        setSuccessMsg(null);
                        setRecoveryStep(2);
                      }}
                    >
                      ¿Ya dispone del código provisto por el Administrador? Continuar
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <div className="cad-auth-field">
                    <label className="cad-auth-label" htmlFor="recovery-email-step2">
                      Correo Electrónico
                    </label>
                    <div className="cad-auth-input-wrap">
                      <span className="cad-auth-input-icon">
                        <MailIcon />
                      </span>
                      <input
                        id="recovery-email-step2"
                        type="email"
                        className="cad-auth-input"
                        placeholder="usuario@constructora-hr.com"
                        value={recoveryEmail}
                        onChange={(e) => setRecoveryEmail(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  <div className="cad-auth-field">
                    <label className="cad-auth-label" htmlFor="recovery-code">
                      Código de Verificación Temporal (6 dígitos)
                    </label>
                    <div className="cad-auth-input-wrap">
                      <span className="cad-auth-input-icon">
                        <LockIcon />
                      </span>
                      <input
                        id="recovery-code"
                        type="text"
                        maxLength={6}
                        className="cad-auth-input"
                        placeholder="Ej. 482910"
                        value={recoveryCode}
                        onChange={(e) => setRecoveryCode(e.target.value.replace(/\D/g, ''))}
                        required
                      />
                    </div>
                    <span style={{ fontSize: '11px', color: '#64748b', marginTop: '5px', display: 'block', lineHeight: '1.4' }}>
                      Código suministrado por el Administrador del sistema (validez de 15 minutos).
                    </span>
                  </div>

                  <div className="cad-auth-field">
                    <label className="cad-auth-label" htmlFor="recovery-new-pass">
                      Nueva Contraseña
                    </label>
                    <div className="cad-auth-input-wrap">
                      <span className="cad-auth-input-icon">
                        <LockIcon />
                      </span>
                      <input
                        id="recovery-new-pass"
                        type={showPassword ? 'text' : 'password'}
                        className="cad-auth-input"
                        placeholder="Mínimo 6 caracteres"
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        required
                      />
                      <button
                        type="button"
                        className="cad-auth-input-action"
                        onClick={() => setShowPassword(!showPassword)}
                        aria-label={showPassword ? 'Ocultar contraseña' : 'Ver contraseña'}
                      >
                        <EyeIcon open={showPassword} />
                      </button>
                    </div>
                  </div>

                  <div className="cad-auth-field">
                    <label className="cad-auth-label" htmlFor="recovery-confirm-pass">
                      Confirmar Nueva Contraseña
                    </label>
                    <div className="cad-auth-input-wrap">
                      <span className="cad-auth-input-icon">
                        <LockIcon />
                      </span>
                      <input
                        id="recovery-confirm-pass"
                        type={showPassword ? 'text' : 'password'}
                        className="cad-auth-input"
                        placeholder="Repita la nueva contraseña"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  <button className="cad-auth-submit-btn" type="submit" disabled={loading}>
                    {loading ? 'RESTABLECIENDO...' : 'RESTABLECER CONTRASEÑA'}
                  </button>

                  <div style={{ textAlign: 'center', marginTop: '12px' }}>
                    <button
                      type="button"
                      className="cad-auth-switch-btn"
                      style={{ fontSize: '12px', color: '#64748b' }}
                      onClick={() => {
                        setError(null);
                        setSuccessMsg(null);
                        setRecoveryStep(1);
                      }}
                    >
                      Volver a solicitar código
                    </button>
                  </div>
                </>
              )}

              <div className="cad-auth-switch-link" style={{ marginTop: '18px' }}>
                <button
                  type="button"
                  className="cad-auth-switch-btn"
                  onClick={() => {
                    setIsRecovering(false);
                    setRecoveryStep(1);
                    setError(null);
                    setSuccessMsg(null);
                  }}
                >
                  Cancelar y volver al inicio de sesión
                </button>
              </div>
            </form>
          ) : isRegistering ? (
            <form className="cad-auth-form" onSubmit={handleRegister}>
              <div className="cad-auth-field">
                <label className="cad-auth-label" htmlFor="reg-username">
                  Nombre Completo
                </label>
                <div className="cad-auth-input-wrap">
                  <span className="cad-auth-input-icon">
                    <UserIcon />
                  </span>
                  <input
                    id="reg-username"
                    type="text"
                    name="username"
                    className="cad-auth-input"
                    placeholder="Ej. Ing. Carlos Mendoza"
                    required
                  />
                </div>
              </div>

              <div className="cad-auth-field">
                <label className="cad-auth-label" htmlFor="reg-email">
                  Correo Electrónico
                </label>
                <div className="cad-auth-input-wrap">
                  <span className="cad-auth-input-icon">
                    <MailIcon />
                  </span>
                  <input
                    id="reg-email"
                    type="email"
                    name="email"
                    className="cad-auth-input"
                    placeholder="usuario@constructora-hr.com"
                    required
                  />
                </div>
              </div>

              <div className="cad-auth-field">
                <label className="cad-auth-label" htmlFor="reg-password">
                  Contraseña de Acceso
                </label>
                <div className="cad-auth-input-wrap">
                  <span className="cad-auth-input-icon">
                    <LockIcon />
                  </span>
                  <input
                    id="reg-password"
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    className="cad-auth-input"
                    placeholder="Mínimo 6 caracteres"
                    required
                  />
                  <button
                    type="button"
                    className="cad-auth-input-action"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Ocultar contraseña' : 'Ver contraseña'}
                  >
                    <EyeIcon open={showPassword} />
                  </button>
                </div>
              </div>

              <button className="cad-auth-submit-btn" type="submit" disabled={loading}>
                {loading ? 'REGISTRANDO...' : 'CREAR CUENTA'}
              </button>

              <div className="cad-auth-divider">
                <span>O ACCEDE CON</span>
              </div>

              <button
                type="button"
                className="cad-auth-google-btn"
                onClick={handleGoogleClick}
                disabled={loading}
              >
                <GoogleIcon />
                <span>Registrarse con Google</span>
              </button>

              <div className="cad-auth-switch-link">
                ¿Ya tiene una cuenta habilitada?
                <button type="button" className="cad-auth-switch-btn" onClick={switchMode}>
                  Iniciar sesión
                </button>
              </div>
            </form>
          ) : (
            <form className="cad-auth-form" onSubmit={handleLogin}>
              <div className="cad-auth-field">
                <label className="cad-auth-label" htmlFor="login-username">
                  Correo o Usuario
                </label>
                <div className="cad-auth-input-wrap">
                  <span className="cad-auth-input-icon">
                    <MailIcon />
                  </span>
                  <input
                    id="login-username"
                    type="text"
                    name="username"
                    className="cad-auth-input"
                    placeholder="Correo o usuario (admin, ingeniero, operador)"
                    value={loginEmail}
                    onChange={(e) => setLoginEmail(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="cad-auth-field">
                <label className="cad-auth-label" htmlFor="login-password">
                  Contraseña
                </label>
                <div className="cad-auth-input-wrap">
                  <span className="cad-auth-input-icon">
                    <LockIcon />
                  </span>
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    className="cad-auth-input"
                    placeholder="••••••••••••"
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    required
                  />
                  <button
                    type="button"
                    className="cad-auth-input-action"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Ocultar contraseña' : 'Ver contraseña'}
                  >
                    <EyeIcon open={showPassword} />
                  </button>
                </div>
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '6px' }}>
                  <button
                    type="button"
                    className="cad-auth-switch-btn"
                    style={{ fontSize: '12px', color: '#0284c7', textDecoration: 'none', padding: 0 }}
                    onClick={() => {
                      setError(null);
                      setSuccessMsg(null);
                      setIsRecovering(true);
                      setRecoveryStep(1);
                      setRecoveryEmail(loginEmail || '');
                    }}
                  >
                    ¿Olvidó su contraseña?
                  </button>
                </div>
              </div>

              <button className="cad-auth-submit-btn" type="submit" disabled={loading}>
                {loading ? 'ACCEDIENDO...' : 'INICIAR SESIÓN'}
              </button>

              {/* ROLES DEMO SIN EMOJIS CON ICONOS TÉCNICOS */}
              <div className="cad-auth-roles-section">
                <div className="cad-auth-roles-label">ROLES DEMO (Clic para autocompletar):</div>
                <div className="cad-auth-roles-grid">
                  <button
                    type="button"
                    className={`cad-auth-role-btn ${selectedRole === 'admin' ? 'active' : ''}`}
                    onClick={() => fillDemo('admin@constructora-hr.com', 'admin123', 'admin')}
                    title="Acceso total como Administrador"
                  >
                    <RoleShieldIcon />
                    <span>Admin</span>
                  </button>
                  <button
                    type="button"
                    className={`cad-auth-role-btn ${selectedRole === 'ingeniero' ? 'active' : ''}`}
                    onClick={() => fillDemo('ingeniero@constructora-hr.com', 'ingeniero123', 'ingeniero')}
                    title="Control de obras e ingeniería"
                  >
                    <RoleDraftingIcon />
                    <span>Ingeniero</span>
                  </button>
                  <button
                    type="button"
                    className={`cad-auth-role-btn ${selectedRole === 'operador' ? 'active' : ''}`}
                    onClick={() => fillDemo('operador@constructora-hr.com', 'operador123', 'operador')}
                    title="Consulta y cálculo de materiales"
                  >
                    <RoleTerminalIcon />
                    <span>Operador</span>
                  </button>
                </div>
              </div>

              <div className="cad-auth-divider">
                <span>O ACCEDE CON</span>
              </div>

              <button
                type="button"
                className="cad-auth-google-btn"
                onClick={handleGoogleClick}
                disabled={loading}
              >
                <GoogleIcon />
                <span>Acceder con Google</span>
              </button>

              <div className="cad-auth-switch-link">
                ¿No tienes una cuenta aún?
                <button type="button" className="cad-auth-switch-btn" onClick={switchMode}>
                  Crear cuenta nueva
                </button>
              </div>
            </form>
          )}
        </section>
      </div>
    </main>
  );
}

/* =========================================================
   COMPONENTES GRÁFICOS E ICONOGRAFÍA INDUSTRIAL SVG
   Sin emojis, líneas limpias y precisión técnica
   ========================================================= */

function CADHexBadge() {
  return (
    <div className="cad-auth-card-badge">
      <div className="cad-auth-hex-badge">
        <svg width="56" height="56" viewBox="0 0 56 56" fill="none" xmlns="http://www.w3.org/2000/svg">
          {/* Hexágono Principal */}
          <polygon
            points="28,4 50,16 50,40 28,52 6,40 6,16"
            fill="#f8fafc"
            stroke="#cbd5e1"
            strokeWidth="1.5"
          />
          {/* Anillo de precisión punteado */}
          <polygon
            points="28,8 46,18 46,38 28,48 10,38 10,18"
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="1"
            strokeDasharray="2,2"
          />
          {/* Monograma HR */}
          <text x="20" y="33" fill="#1e3a29" fontSize="13" fontWeight="900" fontFamily="sans-serif">
            H
          </text>
          <text x="31" y="33" fill="#c2410c" fontSize="13" fontWeight="900" fontFamily="sans-serif">
            R
          </text>
          {/* Candado de estado discreto en esquina */}
          <circle cx="43" cy="43" r="8" fill="#ffffff" stroke="#cbd5e1" strokeWidth="1" />
          <path
            d="M40 43 v-2 a3 3 0 0 1 6 0 v2 M39 43 h8 v6 h-8 z"
            stroke="#166534"
            strokeWidth="1"
            fill="#dcfce7"
          />
        </svg>
      </div>
    </div>
  );
}

function CADBlueprintIllustration() {
  return (
    <svg
      viewBox="0 0 540 220"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="cad-auth-blueprint-svg"
      aria-label="Plano esquemático de nave industrial y grúa"
    >
      {/* Marcas de Referencia Datum (+) */}
      <g stroke="#94a3b8" strokeWidth="1" opacity="0.6">
        <path d="M 20 40 L 28 40 M 24 36 L 24 44" />
        <path d="M 180 40 L 188 40 M 184 36 L 184 44" />
        <path d="M 340 40 L 348 40 M 344 36 L 344 44" />
        <path d="M 500 40 L 508 40 M 504 36 L 504 44" />
        <path d="M 20 180 L 28 180 M 24 176 L 24 184" />
        <path d="M 500 180 L 508 180 M 504 176 L 504 184" />
      </g>

      {/* Línea de Cota de Suelo / Superficie de Asiento */}
      <line x1="10" y1="185" x2="530" y2="185" stroke="#475569" strokeWidth="1.5" />
      {/* Rayado geotécnico de apoyo */}
      <g stroke="#cbd5e1" strokeWidth="1">
        <line x1="20" y1="185" x2="12" y2="195" />
        <line x1="50" y1="185" x2="42" y2="195" />
        <line x1="80" y1="185" x2="72" y2="195" />
        <line x1="110" y1="185" x2="102" y2="195" />
        <line x1="140" y1="185" x2="132" y2="195" />
        <line x1="170" y1="185" x2="162" y2="195" />
        <line x1="200" y1="185" x2="192" y2="195" />
        <line x1="230" y1="185" x2="222" y2="195" />
        <line x1="260" y1="185" x2="252" y2="195" />
      </g>

      {/* NAVE INDUSTRIAL PRINCIPAL (Izquierda) */}
      {/* Zapatas de concreto */}
      <rect x="36" y="180" width="22" height="10" fill="#f1f5f9" stroke="#1e3a29" strokeWidth="1.5" />
      <rect x="216" y="180" width="22" height="10" fill="#f1f5f9" stroke="#1e3a29" strokeWidth="1.5" />
      {/* Columnas de acero con perfil */}
      <rect x="42" y="105" width="10" height="75" fill="#f8fafc" stroke="#1e3a29" strokeWidth="1.5" />
      <rect x="222" y="105" width="10" height="75" fill="#f8fafc" stroke="#1e3a29" strokeWidth="1.5" />

      {/* Cercha de Cubierta a Dos Aguas */}
      <line x1="42" y1="105" x2="137" y2="60" stroke="#1e3a29" strokeWidth="1.75" />
      <line x1="137" y1="60" x2="232" y2="105" stroke="#1e3a29" strokeWidth="1.75" />
      <line x1="42" y1="105" x2="232" y2="105" stroke="#1e3a29" strokeWidth="1.5" />

      {/* Celosía interna con montantes y diagonales */}
      <line x1="137" y1="60" x2="137" y2="105" stroke="#2D5A33" strokeWidth="1.2" />
      <line x1="74" y1="90" x2="74" y2="105" stroke="#2D5A33" strokeWidth="1" />
      <line x1="74" y1="105" x2="105" y2="75" stroke="#2D5A33" strokeWidth="1" />
      <line x1="105" y1="75" x2="105" y2="105" stroke="#2D5A33" strokeWidth="1" />
      <line x1="105" y1="105" x2="137" y2="60" stroke="#2D5A33" strokeWidth="1" />
      <line x1="200" y1="90" x2="200" y2="105" stroke="#2D5A33" strokeWidth="1" />
      <line x1="200" y1="105" x2="169" y2="75" stroke="#2D5A33" strokeWidth="1" />
      <line x1="169" y1="75" x2="169" y2="105" stroke="#2D5A33" strokeWidth="1" />
      <line x1="169" y1="105" x2="137" y2="60" stroke="#2D5A33" strokeWidth="1" />

      {/* Ménsulas y Viga Carrilera del Puente Grúa */}
      <rect x="52" y="125" width="8" height="6" fill="#1e3a29" />
      <rect x="214" y="125" width="8" height="6" fill="#1e3a29" />
      <line x1="56" y1="126" x2="218" y2="126" stroke="#475569" strokeWidth="2" strokeDasharray="3,1" />
      {/* Carro de Izaje y Gancho */}
      <rect x="125" y="123" width="18" height="6" fill="#D66928" rx="1" />
      <line x1="134" y1="129" x2="134" y2="145" stroke="#475569" strokeWidth="1.2" />
      <path d="M 132 145 C 132 150, 136 150, 136 147" stroke="#475569" strokeWidth="1.5" fill="none" />

      {/* Cotas Superiores Nave Principal */}
      <line x1="42" y1="45" x2="232" y2="45" stroke="#D66928" strokeWidth="0.8" />
      <line x1="42" y1="40" x2="42" y2="50" stroke="#D66928" strokeWidth="0.8" />
      <line x1="232" y1="40" x2="232" y2="50" stroke="#D66928" strokeWidth="0.8" />
      <line x1="42" y1="45" x2="42" y2="105" stroke="#D66928" strokeWidth="0.6" strokeDasharray="2,2" />
      <line x1="232" y1="45" x2="232" y2="105" stroke="#D66928" strokeWidth="0.6" strokeDasharray="2,2" />
      <text x="137" y="41" fill="#D66928" fontSize="9" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
        24.00 m (Nave Logística)
      </text>

      {/* Cota Vertical Izquierda */}
      <line x1="28" y1="105" x2="28" y2="185" stroke="#D66928" strokeWidth="0.8" />
      <line x1="25" y1="105" x2="31" y2="105" stroke="#D66928" strokeWidth="0.8" />
      <line x1="25" y1="185" x2="31" y2="185" stroke="#D66928" strokeWidth="0.8" />
      <text x="24" y="148" fill="#D66928" fontSize="8" fontFamily="monospace" textAnchor="end">
        h = 7.50 m
      </text>

      {/* MÓDULO SECUNDARIO / TALLER ADJUNTO */}
      <rect x="270" y="125" width="130" height="60" fill="#f8fafc" stroke="#334155" strokeWidth="1.5" />
      <rect x="305" y="145" width="45" height="40" fill="#f1f5f9" stroke="#475569" strokeWidth="1.2" />
      <line x1="305" y1="155" x2="350" y2="155" stroke="#cbd5e1" strokeWidth="1" />
      <line x1="305" y1="165" x2="350" y2="165" stroke="#cbd5e1" strokeWidth="1" />
      <line x1="305" y1="175" x2="350" y2="175" stroke="#cbd5e1" strokeWidth="1" />
      <line x1="265" y1="125" x2="405" y2="125" stroke="#1e3a29" strokeWidth="2" />
      <line x1="270" y1="135" x2="400" y2="135" stroke="#94a3b8" strokeWidth="0.8" strokeDasharray="3,2" />

      {/* GRÚA TORRE DE CONSTRUCCIÓN */}
      <g stroke="#1e3a29" strokeWidth="1.2">
        <line x1="450" y1="60" x2="450" y2="185" />
        <line x1="462" y1="60" x2="462" y2="185" />
        <line x1="450" y1="185" x2="462" y2="165" />
        <line x1="450" y1="165" x2="462" y2="185" />
        <line x1="450" y1="165" x2="462" y2="145" />
        <line x1="450" y1="145" x2="462" y2="165" />
        <line x1="450" y1="145" x2="462" y2="125" />
        <line x1="450" y1="125" x2="462" y2="145" />
        <line x1="450" y1="125" x2="462" y2="105" />
        <line x1="450" y1="105" x2="462" y2="125" />
        <line x1="450" y1="105" x2="462" y2="85" />
        <line x1="450" y1="85" x2="462" y2="105" />
        <line x1="450" y1="85" x2="462" y2="65" />
        <line x1="450" y1="65" x2="462" y2="85" />
      </g>
      <rect x="446" y="52" width="20" height="12" fill="#1e3a29" rx="1" />
      <polygon points="456,30 450,52 462,52" fill="#f8fafc" stroke="#1e3a29" strokeWidth="1.2" />

      <line x1="395" y1="60" x2="525" y2="60" stroke="#1e3a29" strokeWidth="1.5" />
      <line x1="395" y1="67" x2="525" y2="67" stroke="#1e3a29" strokeWidth="1" />
      <line x1="462" y1="67" x2="475" y2="60" stroke="#1e3a29" strokeWidth="0.8" />
      <line x1="475" y1="67" x2="490" y2="60" stroke="#1e3a29" strokeWidth="0.8" />
      <line x1="490" y1="67" x2="505" y2="60" stroke="#1e3a29" strokeWidth="0.8" />
      <line x1="505" y1="67" x2="520" y2="60" stroke="#1e3a29" strokeWidth="0.8" />
      <rect x="390" y="58" width="16" height="14" fill="#c2410c" rx="1" stroke="#9a3412" strokeWidth="1" />
      <line x1="456" y1="30" x2="400" y2="60" stroke="#D66928" strokeWidth="0.8" />
      <line x1="456" y1="30" x2="500" y2="60" stroke="#D66928" strokeWidth="0.8" />

      {/* Carro de Izaje, Cable y Bloque de Carga */}
      <rect x="488" y="67" width="10" height="5" fill="#1e3a29" />
      <line x1="493" y1="72" x2="493" y2="105" stroke="#475569" strokeWidth="1" />
      <polygon points="493,105 487,112 499,112" fill="#f8fafc" stroke="#1e3a29" strokeWidth="1" />
      <rect x="484" y="112" width="18" height="14" fill="#f1f5f9" stroke="#1e3a29" strokeWidth="1.2" />
      <line x1="484" y1="119" x2="502" y2="119" stroke="#94a3b8" strokeWidth="0.8" />
      <line x1="493" y1="112" x2="493" y2="126" stroke="#94a3b8" strokeWidth="0.8" />
    </svg>
  );
}

/* =========================================================
   ICONOS SVG DEL SISTEMA
   ========================================================= */

function MailIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
      <polyline points="22,6 12,13 2,6" />
    </svg>
  );
}

function LockIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  );
}

function UserIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  );
}

function EyeIcon({ open }) {
  if (open) {
    return (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
        <circle cx="12" cy="12" r="3" />
      </svg>
    );
  }
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
      <line x1="1" y1="1" x2="23" y2="23" />
    </svg>
  );
}

function RoleShieldIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0f172a" strokeWidth="2">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    </svg>
  );
}

function RoleDraftingIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0369a1" strokeWidth="2">
      <circle cx="12" cy="12" r="10" />
      <polyline points="12 6 12 12 16 14" />
    </svg>
  );
}

function RoleTerminalIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#15803d" strokeWidth="2">
      <rect x="2" y="3" width="20" height="14" rx="2" ry="2" />
      <line x1="8" y1="21" x2="16" y2="21" />
      <line x1="12" y1="17" x2="12" y2="21" />
    </svg>
  );
}

function GoogleIcon({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" style={{ display: 'inline-block', verticalAlign: 'middle' }}>
      <path
        fill="#4285F4"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
      />
      <path
        fill="#34A853"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="#FBBC05"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
      />
      <path
        fill="#EA4335"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
      />
    </svg>
  );
}

export default LoginPage;
