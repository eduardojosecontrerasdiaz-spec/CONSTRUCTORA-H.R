# CONSTRUCTORA-H.R — API Backend (Flask + SQLAlchemy)

Backend RESTful del sistema CONSTRUCTORA-H.R para gestión de cotizaciones, presupuestos de construcción, catálogo de materiales, seguimiento de clientes y cálculo paramétrico por metro cuadrado ($m^2$).

---

## ⚙️ Configuración y Puesta en Marcha

### 1. Entorno Virtual y Dependencias
```powershell
cd Back-end
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

### 2. Variables de Entorno (`.env`)
Configure las siguientes claves en su archivo `.env` (guíese de `.env.example`).
Para entornos de producción, genere una clave criptográficamente segura ejecutando:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Plantilla de configuración (`.env`):
```env
SECRET_KEY=<GENERAR_CON_PYTHON_SECRETS_TOKEN_URLSAFE_48>
FLASK_ENV=development
USE_SQLITE=true
DATABASE_URL=mysql+pymysql://usuario:clave@localhost:3306/constructora_hr
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### 3. Migración de Base de Datos
Para incorporar la clave foránea `id_cliente` en la tabla `proyecto` y preservar los registros existentes:
```powershell
python database/migracion_id_cliente.py
```

### 4. Datos Iniciales (Seed - Credenciales Demo SENA)
```powershell
python database/seed.py
```
*Usuarios de demostración preconfigurados para sustentación SENA (Botones demo en Login):*
- **Administrador:** `admin@constructora-hr.com` / `admin123`
- **Ingeniero:** `ingeniero@constructora-hr.com` / `ingeniero123`
- **Operador:** `operador@constructora-hr.com` / `operador123`

### 5. Iniciar la API
```powershell
python run.py
```
Servidor activo en: `http://127.0.0.1:8000`

---

## 🧪 Pruebas Automatizadas

Todas las suites de prueba se ejecutan en memoria de forma aislada y sin requerir conexión externa:

```powershell
$env:PYTHONPATH = "Back-end"
python -m unittest discover -s tests
```

**Resultado de Auditoría y Verificación Automatizada:**
- **Pruebas ejecutadas:** 207
- **Pruebas aprobadas:** 207 (100%)
- **Fallos:** 0
- **Errores:** 0
- **Estado:** APTO PARA PRODUCCIÓN Y SUSTENTACIÓN SENA
