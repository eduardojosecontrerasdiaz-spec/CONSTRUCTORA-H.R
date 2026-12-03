import os
import math
import logging
from collections import Counter
from urllib.parse import quote_plus

from flask import Flask, current_app
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv

from app.config.database import db

logger = logging.getLogger(__name__)

# Instancia global del limitador de peticiones (Rate Limiter)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri="memory://",
    strategy="fixed-window"
)

@limiter.request_filter
def exempt_testing():
    """Desactiva automáticamente el rate limiting cuando la aplicación está en modo prueba."""
    return current_app.config.get("TESTING", False) or not current_app.config.get("RATELIMIT_ENABLED", True)

dotenv_path = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
else:
    load_dotenv()


CLAVES_DEBILES_PROHIBIDAS = {
    "secret", "secretkey", "secret_key", "admin", "123456", "password",
    "constructora_hr_secret_key_2026_dev_mode", "changeme", "default",
    "constructora_hr_secret_key_2026_produccion_segura_32char",
    "clave_secreta_super_segura_de_produccion_con_minimo_32_caracteres",
    "super_secret_key_for_security_test_suite_2026",
    "a_very_secure_and_long_secret_key_for_v2_suite_2026",
    "constructora_hr_secret_key_2026",
    "test_secret_key", "example_secret_key_for_production",
    "clave_de_ejemplo_publicada_en_documentacion_2026"
}

PLACEHOLDERS_PROHIBIDOS = [
    "<generar_clave_aleatoria_hex_64_caracteres>",
    "generar_clave_aleatoria_hex_64_caracteres",
    "<generar_con_python_secrets_token_urlsafe_48>",
    "<generar_clave_aleatoria",
    "<tu_clave_secreta",
    "<your_secret_key",
    "your_secret_key",
    "tu_clave_secreta",
    "changeme",
    "replace_me",
    "your_secret",
    "secret_key_here",
]


def _tiene_secuencia_continua(s, umbral=5):
    """
    Detecta secuencias consecutivas de caracteres ASCII ascendentes o descendentes
    (ej. 'abcdef', '012345', 'fedcba', '987654').
    """
    if len(s) < umbral:
        return False
    consecutivos_asc = 1
    consecutivos_desc = 1
    for i in range(1, len(s)):
        diff = ord(s[i]) - ord(s[i - 1])
        if diff == 1:
            consecutivos_asc += 1
            consecutivos_desc = 1
            if consecutivos_asc >= umbral:
                return True
        elif diff == -1:
            consecutivos_desc += 1
            consecutivos_asc = 1
            if consecutivos_desc >= umbral:
                return True
        else:
            consecutivos_asc = 1
            consecutivos_desc = 1
    return False


def validar_secret_key_produccion(secret_key):
    """
    Valida rigurosamente la SECRET_KEY para entornos de producción (FLASK_ENV=production).
    Rechaza:
    1. Clave ausente, nula o vacía.
    2. Longitud menor a 32 caracteres.
    3. Marcadores de posición explícitos (<...>, YOUR_SECRET_KEY, etc.).
    4. Valores predeterminados conocidos, claves publicadas en documentación o ejemplos.
    5. Cadenas repetidas, de baja entropía o baja diversidad de caracteres.
    6. Cadenas con secuencias ordenadas de caracteres (ej. 'abcdef...', '012345...').
    """
    if not secret_key or not isinstance(secret_key, str) or not secret_key.strip():
        raise RuntimeError("CRÍTICO: No se puede iniciar en producción sin definir SECRET_KEY en las variables de entorno.")

    clave = secret_key.strip()

    if len(clave) < 32:
        raise RuntimeError("CRÍTICO: En producción, SECRET_KEY debe contener al menos 32 caracteres criptográficamente seguros.")

    clave_lower = clave.lower()

    if (clave.startswith("<") or clave.endswith(">")) or any(ph in clave_lower for ph in PLACEHOLDERS_PROHIBIDOS) or "poner_aqui" in clave_lower:
        raise RuntimeError("CRÍTICO: SECRET_KEY en producción contiene un marcador de posición inválido. Genere una clave secreta real.")

    # Rechazo de claves de ejemplo publicadas y palabras predeterminadas inseguras
    terminos_prohibidos = [
        "default_secret", "cambiar_esta_clave", "development_mode",
        "flask_development", "dev_mode", "clave_secreta", "super_segura",
        "produccion_segura", "constructora_hr_secret", "example_key"
    ]
    if clave_lower in CLAVES_DEBILES_PROHIBIDAS or any(w in clave_lower for w in terminos_prohibidos):
        raise RuntimeError("CRÍTICO: SECRET_KEY en producción no puede ser una clave débil, predeterminada o publicada en la documentación.")

    # Diversidad real de caracteres únicos
    if len(set(clave)) < 10:
        raise RuntimeError("CRÍTICO: SECRET_KEY en producción carece de suficiente entropía (menos de 10 caracteres únicos).")

    # Detección de cadenas repetitivas o periódicas
    for tam_bloque in range(1, 16):
        bloque = clave[:tam_bloque]
        repeticiones = len(clave) // tam_bloque
        if repeticiones >= 3 and bloque * repeticiones == clave[:tam_bloque * repeticiones]:
            raise RuntimeError("CRÍTICO: SECRET_KEY en producción contiene patrones repetidos de baja entropía.")

    # Detección de patrones secuenciales
    if _tiene_secuencia_continua(clave, umbral=5):
        raise RuntimeError("CRÍTICO: SECRET_KEY en producción contiene secuencias predecibles o consecutivas de caracteres.")

    # Entropía de Shannon (mínimo 3.0 bits por carácter para 32+ caracteres)
    longitud = len(clave)
    conteos = Counter(clave)
    entropia = -sum((c / longitud) * math.log2(c / longitud) for c in conteos.values())
    if entropia < 3.0:
        raise RuntimeError("CRÍTICO: SECRET_KEY en producción carece de suficiente entropía criptográfica.")

    return True


def create_app(test_config=None):
    app = Flask(__name__)

    # Soporte para proxy inverso de producción (Railway, Docker, Nginx)
    # Permite a Flask y Flask-Limiter leer la IP real del cliente desde las cabeceras X-Forwarded-*
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    flask_env = os.getenv("FLASK_ENV", "development").lower()

    # 1. Configuración de seguridad para CORS
    # Se restringen los orígenes permitidos evitando comodín '*' con credenciales habilitadas
    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    )
    allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

    # Rechazo estricto de comodín '*' con credenciales habilitadas (OWASP)
    if "*" in allowed_origins:
        if flask_env == "production":
            raise RuntimeError(
                "Configuración de seguridad inválida: no se permite el comodín '*' en CORS_ORIGINS cuando las credenciales están habilitadas."
            )
        supports_credentials = False
    else:
        supports_credentials = True

    CORS(
        app,
        resources={r"/api/*": {"origins": allowed_origins}},
        supports_credentials=supports_credentials
    )

    # 2. Configuración de SECRET_KEY con detección de producción
    secret_key = os.getenv("SECRET_KEY")

    if flask_env == "production":
        validar_secret_key_produccion(secret_key)
    else:
        if not secret_key:
            secret_key = "constructora_hr_secret_key_2026_dev_mode"

    app.config["SECRET_KEY"] = secret_key

    # 3. Base de datos
    if test_config:
        app.config.update(test_config)
    else:
        use_sqlite = os.getenv("USE_SQLITE", "false").lower() in ("true", "1", "yes")
        if use_sqlite:
            app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///constructora_hr.db"
        else:
            db_user = os.getenv("DB_USER", "root")
            db_password = os.getenv("DB_PASSWORD", "")
            db_host = os.getenv("DB_HOST", "127.0.0.1")
            db_port = os.getenv("DB_PORT", "3306")
            raw_db_name = os.getenv("DB_NAME", "constructora_hr_db")
            db_name = quote_plus(raw_db_name) if raw_db_name else "constructora_hr_db"

            app.config["SQLALCHEMY_DATABASE_URI"] = (
                f"mysql+pymysql://{db_user}:{db_password}"
                f"@{db_host}:{db_port}/{db_name}"
            )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # 4. Limitador de peticiones (Rate Limiter)
    # Se desactiva automáticamente cuando TESTING es True
    if app.config.get("TESTING", False):
        app.config["RATELIMIT_ENABLED"] = False

    limiter.init_app(app)

    db.init_app(app)

    with app.app_context():
        from app import models

        # NOTA DE ARQUITECTURA: El DDL automático en el arranque de Flask ha sido eliminado completamente.
        # Las modificaciones estructurales se ejecutan de forma explícita, auditable e idempotente
        # mediante los scripts de migración en database/ (migracion_id_cliente.py y migracion_detalle_presupuesto.py).
        # El arranque de Flask NO altera la estructura de tablas.

        # Registrar todos los Blueprints de la API
        from app.routes.auth_routes import auth_bp
        from app.routes.cliente_routes import cliente_bp
        from app.routes.proyecto_routes import proyecto_bp
        from app.routes.material_routes import material_bp
        from app.routes.precio_routes import precio_bp
        from app.routes.presupuesto_routes import presupuesto_bp
        from app.routes.reporte_routes import reporte_bp
        from app.routes.plantilla_routes import plantilla_bp
        from app.routes.notificacion_routes import notificacion_bp
        from app.routes.usuario_routes import usuario_bp
        from app.routes.auditoria_routes import auditoria_bp
        from app.routes.ingreso_routes import ingreso_bp
        from app.routes.egreso_routes import egreso_bp

        app.register_blueprint(auth_bp, url_prefix="/api/auth")
        app.register_blueprint(cliente_bp, url_prefix="/api")
        app.register_blueprint(proyecto_bp, url_prefix="/api")
        app.register_blueprint(material_bp, url_prefix="/api")
        app.register_blueprint(precio_bp, url_prefix="/api")
        app.register_blueprint(presupuesto_bp, url_prefix="/api")
        app.register_blueprint(reporte_bp, url_prefix="/api")
        app.register_blueprint(plantilla_bp, url_prefix="/api")
        app.register_blueprint(notificacion_bp, url_prefix="/api")
        app.register_blueprint(usuario_bp, url_prefix="/api")
        app.register_blueprint(auditoria_bp, url_prefix="/api")
        app.register_blueprint(ingreso_bp, url_prefix="/api")
        app.register_blueprint(egreso_bp, url_prefix="/api")

    # Endpoint ligero de comprobación de salud para Railway y Docker
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return {
            "status": "healthy",
            "service": "CONSTRUCTORA-H.R API",
            "environment": flask_env
        }, 200

    # 5. Cabeceras de seguridad HTTP
    @app.after_request
    def agregar_cabeceras_seguridad(response):
        # Prevenir MIME-sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Protección contra clickjacking y control de marcos
        # IMPORTANTE: No se bloquean respuestas PDF para permitir su correcta previsualización/descarga
        content_type = response.headers.get("Content-Type", "")
        if "application/pdf" not in content_type:
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"

        # HSTS (Strict-Transport-Security) activo exclusivamente en producción
        if flask_env == "production" or os.getenv("FLASK_ENV", "").lower() == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response

    return app
