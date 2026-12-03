# CONSTRUCTORA-H.R — Sistema Integral de Gestión de Presupuestos y Obras

Plataforma empresarial de software diseñada para la estimación de costos, control de presupuestos con cálculo en vivo por metro cuadrado ($m^2$), gestión de clientes y obras, catálogo de materiales con seguimiento de mercado y versionado auditable para empresas del sector construcción.

\---

## &#x20;Arquitectura del Sistema

El sistema implementa una arquitectura desacoplada y robusta:

```
\\\[ Cliente Web (React 19 + Vite) ]
          │  HTTP / REST (JSON) + Bearer JWT
          ▼
\\\[ API Backend (Flask 3.0 + Marshmallow + SQLAlchemy 2.0) ]
    ├── Controladores \\\& Rutas REST protegidas (@token\\\_required, @roles\\\_required)
    ├── Capa de Servicios de Negocio (Transacciones Atómicas \\\& Redondeo Decimal ROUND\\\_HALF\\\_UP)
    ├── Validación Estricta de Esquemas (Marshmallow)
    ├── Tareas en Segundo Plano y Scraping Asistido (Playwright Chromium)
    └── Capa de Persistencia (MySQL 8.0 en Producción / SQLite en Desarrollo y Tests)
```

### Relación Canónica de Datos

```
Cliente (1) ──< Proyecto (N) ──< Presupuesto (N) ──< DetallePresupuesto (N)
                                        │
                                        └──< VersionPresupuesto (Histórico auditado)
```

\---

## &#x20;Requisitos del Entorno

* **Python:** 3.10 o superior (verificado en Python 3.14).
* **Node.js:** 18.0 o superior (verificado con npm / Vite).
* **Base de Datos:** MySQL 8.0+ (PyMySQL) o SQLite 3 (modo aislado de desarrollo).
* **Navegador Headless:** Playwright Chromium (para scraper de Homecenter).

\---

## &#x20;Puesta en Marcha Rápida

### 1\. Backend (Flask API)

1. **Ingresar a la carpeta y activar el entorno virtual:**

```powershell
   cd Back-end
   .\\\\venv\\\\Scripts\\\\Activate.ps1
   ```

2. **Instalar dependencias:**

```powershell
   pip install -r requirements.txt
   ```

3. **Instalar navegadores para Web Scraping (Playwright):**

```powershell
   playwright install chromium
   ```

4. **Configuración de Variables de Entorno (`.env`):**
Copie el archivo base si no existe `.env`:

```powershell
   cp .env.example .env
   ```

*Variables principales:*

* `SECRET\\\_KEY`: Llave criptográfica obligatoria para firma de JWT (mínimo 32 caracteres). Para producción genere una clave segura con: `python -c "import secrets; print(secrets.token\\\_urlsafe(48))"`.
* `USE\\\_SQLITE`: `true` para desarrollo rápido / pruebas sin MySQL (`false` para MySQL).
* `DATABASE\\\_URL`: `mysql+pymysql://usuario:clave@localhost:3306/constructora\\\_hr`.
* `CORS\\\_ORIGINS`: Orígenes autorizados separados por coma (ej. `http://localhost:5173,http://127.0.0.1:5173`).
5. **Migración de Base de Datos (Relación `id\\\_cliente` en Proyectos):**
Para vincular proyectos existentes con la tabla de clientes de forma segura e idempotente:

```powershell
   python database/migracion\\\_id\\\_cliente.py
   ```

6. **Poblar datos iniciales y usuarios de demostración (Seed - Sustentación SENA):**

```powershell
   python database/seed.py
   ```

*Cuentas de demostración preconfiguradas para sustentación (Botones de acceso rápido en el login):*

* **Administrador:** `admin@constructora-hr.com` / `admin123`
* **Ingeniero:** `ingeniero@constructora-hr.com` / `ingeniero123`
* **Operador:** `operador@constructora-hr.com` / `operador123`
7. **Iniciar el servidor API:**

```powershell
   python run.py
   ```

Disponible en: `http://127.0.0.1:8000`

\---

### 2\. Frontend (React 19 + Vite)

1. **Ingresar a la carpeta de la aplicación cliente:**

```powershell
   cd Front-end/Constructora-H.R
   ```

2. **Instalar dependencias:**

```powershell
   npm install
   ```

3. **Iniciar el servidor de desarrollo:**

```powershell
   npm run dev
   ```

Disponible en: `http://localhost:5173`

4. **Compilar para producción:**

```powershell
   npm run build
   ```

\---

## &#x20;Pruebas Automatizadas

El proyecto cuenta con una suite completa de pruebas unitarias y de integración que validan modelos, servicios, esquemas de validación, seguridad de rutas, scrapers y migraciones.

### Comando de Ejecución:

```powershell
cd Back-end
$env:PYTHONPATH = "Back-end"
python -m unittest discover -s tests
```

### Resultados de Auditoría y Verificación:

* **Total de pruebas ejecutadas:** 207
* **Pruebas aprobadas:** 207 (100%)
* **Pruebas fallidas:** 0
* **Errores:** 0
* **Pruebas omitidas:** 0
* **Tiempo de ejecución promedio:** \~30 segundos

\---

## &#x20;Modelo de Seguridad y Autorización

1. **Autenticación Basada en Tokens (JWT):**

   * Todas las rutas privadas requieren encabezado `Authorization: Bearer <token>`.
   * Validación estricta contra base de datos: rechazo de usuarios inactivos o inexistentes.
   * Protección contra secretos débiles en producción.
2. **Control de Acceso Basado en Roles (RBAC):**

   * **Jefe / Administrador:** Gestión administrativa general, altas/bajas de clientes y proyectos, aprobación de presupuestos.
   * **Supervisor:** Gestión operativa y edición de presupuestos en los proyectos a su cargo. Bloqueo estricto contra acceso a proyectos ajenos (HTTP 403 Forbidden).
3. **CORS Seguro:**

   * Orígenes explícitos configurables mediante `CORS\\\_ORIGINS`.
   * Prohibido el comodín `\\\*` cuando las credenciales están habilitadas.
4. **Integridad Referencial y Borrado Lógico:**

   * La eliminación física de clientes con proyectos históricos está bloqueada para prevenir pérdida de datos.
   * La eliminación física de proyectos con presupuestos está bloqueada; se ofrece desactivación lógica controlada.

